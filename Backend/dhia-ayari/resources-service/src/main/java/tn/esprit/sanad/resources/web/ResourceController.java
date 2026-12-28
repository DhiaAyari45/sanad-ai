package tn.esprit.sanad.resources.web;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import feign.FeignException;
import tn.esprit.sanad.resources.MedicineAvailabilityCache;
import tn.esprit.sanad.resources.client.AccreditationClient;
import java.time.Instant;
import java.util.Comparator;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;

@RestController
public class ResourceController {
    private final JdbcTemplate db;
    private final ObjectMapper json;
    private final MedicineAvailabilityCache availability;
    private final AccreditationClient accreditation;

    public ResourceController(JdbcTemplate db,ObjectMapper json,MedicineAvailabilityCache availability,
                              AccreditationClient accreditation) {
        this.db = db; this.json=json; this.availability=availability; this.accreditation=accreditation;
    }

    public record FacilityInput(String name, String zone, double lon, double lat) {}
    public record MedicineInput(String code, String name) {}
    public record StockInput(int delta, int version, int seuilCritique) {}
    public record CampaignInput(String besoinId, int quantiteCible) {}
    public record StatusInput(String status) {}
    public record DonationInput(int quantite) {}

    @PostMapping("/api/resources/structures")
    @ResponseStatus(HttpStatus.CREATED)
    public Map<String, Object> createFacility(@RequestBody FacilityInput input, @AuthenticationPrincipal Jwt jwt) {
        requireRole(jwt, "organisation");
        requireAccreditation(jwt);
        if (input.name() == null || input.name().isBlank() || input.zone() == null || input.zone().isBlank()
                || Math.abs(input.lon()) > 180 || Math.abs(input.lat()) > 90) badRequest();
        String id = UUID.randomUUID().toString();
        db.update("INSERT INTO facility(id,owner_sub,name,zone,lon,lat) VALUES (?,?,?,?,?,?)",
                id, jwt.getSubject(), input.name().trim(), input.zone().trim(), input.lon(), input.lat());
        availability.invalidateAfterCommit();
        return Map.of("id", id, "name", input.name().trim(), "zone", input.zone().trim());
    }

    @PostMapping("/api/resources/medicines")
    @ResponseStatus(HttpStatus.CREATED)
    public Map<String, String> createMedicine(@RequestBody MedicineInput input, @AuthenticationPrincipal Jwt jwt) {
        requireRole(jwt, "admin");
        if (input.code() == null || !input.code().matches("[A-Za-z0-9_.-]{1,80}")
                || input.name() == null || input.name().isBlank()) badRequest();
        db.update("INSERT INTO medicine(code,name) VALUES (?,?) ON CONFLICT (code) DO UPDATE SET name=EXCLUDED.name",
                input.code().trim(), input.name().trim());
        availability.invalidateAfterCommit();
        return Map.of("code", input.code().trim(), "name", input.name().trim());
    }

    @GetMapping("/api/resources/medicines")
    public List<Map<String, Object>> medicines(@RequestParam(defaultValue = "") String q,
                                                 @RequestParam(defaultValue = "") String zone) {
        if (q.length()>100 || zone.length()>100) badRequest();
        String revision=availability.revision();
        List<Map<String,Object>> cached=availability.read(revision,q,zone);
        if (cached!=null) return cached;
        List<Map<String,Object>> result=db.queryForList("SELECT m.code,m.name,f.id AS facility_id,f.name AS facility_name,f.zone,"
                + "s.quantity,s.critical_threshold,s.version,s.updated_at FROM medicine m "
                + "JOIN stock s ON s.medicine_code=m.code JOIN facility f ON f.id=s.facility_id "
                + "WHERE f.active=true AND (LOWER(m.name) LIKE LOWER(?) OR LOWER(m.code) LIKE LOWER(?)) "
                + "AND LOWER(f.zone) LIKE LOWER(?) ORDER BY m.name,f.name",
                "%"+q+"%", "%"+q+"%", "%"+zone+"%");
        availability.write(revision,q,zone,result);
        return result;
    }

    @PatchMapping("/api/resources/structures/{id}/stocks/{code}")
    @Transactional
    public Map<String, Object> updateStock(@PathVariable String id, @PathVariable String code,
                                            @RequestBody StockInput input, @AuthenticationPrincipal Jwt jwt) {
        ownerOfFacility(id, jwt);
        if (input.version() < 0 || input.seuilCritique() < 0 || input.delta() == 0) badRequest();
        if (db.queryForObject("SELECT count(*) FROM medicine WHERE code=?", Integer.class, code) == 0)
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "Médicament inconnu");
        int updated = db.update("UPDATE stock SET quantity=quantity+?,critical_threshold=?,version=version+1,"
                + "updated_at=CURRENT_TIMESTAMP WHERE facility_id=? AND medicine_code=? AND version=? AND quantity+?>=0",
                input.delta(), input.seuilCritique(), id, code, input.version(), input.delta());
        if (updated == 0 && input.version() == 0 && input.delta() > 0) {
            updated = db.update("INSERT INTO stock(facility_id,medicine_code,quantity,critical_threshold,version) "
                    + "VALUES (?,?,?,?,1) ON CONFLICT DO NOTHING", id, code, input.delta(), input.seuilCritique());
        }
        if (updated == 0) throw new ResponseStatusException(HttpStatus.CONFLICT, "Version obsolète ou stock insuffisant");
        db.update("INSERT INTO stock_movement(id,facility_id,medicine_code,delta,actor_sub) VALUES (?,?,?,?,?)",
                UUID.randomUUID().toString(), id, code, input.delta(), jwt.getSubject());
        Map<String,Object> result = db.queryForMap("SELECT facility_id,medicine_code,quantity,critical_threshold,version,updated_at "
                + "FROM stock WHERE facility_id=? AND medicine_code=?", id, code);
        String eventId=UUID.randomUUID().toString();
        String payload="{\"eventId\":\"%s\",\"eventType\":\"StockUpdated\",\"aggregateId\":\"%s\","
            +"\"correlationId\":\"%s\",\"occurredAt\":\"%s\",\"schemaVersion\":1,"
            +"\"payload\":{\"structureId\":\"%s\",\"codeMedicament\":\"%s\",\"quantite\":%d}}";
        payload=payload.formatted(eventId,id,UUID.randomUUID(),Instant.now(),id,code,
            ((Number)result.get("quantity")).intValue());
        db.update("INSERT INTO resource_outbox(id,routing_key,payload) VALUES (?,'stock.updated',?)",eventId,payload);
        int quantity=((Number)result.get("quantity")).intValue();
        if (quantity<=input.seuilCritique()) {
            String criticalId=UUID.randomUUID().toString();
            String critical="{\"eventId\":\"%s\",\"eventType\":\"StockCritical\",\"aggregateId\":\"%s\","
                +"\"correlationId\":\"%s\",\"occurredAt\":\"%s\",\"schemaVersion\":1,"
                +"\"payload\":{\"structureId\":\"%s\",\"codeMedicament\":\"%s\","
                +"\"quantite\":%d,\"ownerSub\":\"%s\"}}";
            critical=critical.formatted(criticalId,id,UUID.randomUUID(),Instant.now(),id,code,
                quantity,jwt.getSubject());
            db.update("INSERT INTO resource_outbox(id,routing_key,payload) VALUES (?,'stock.critical',?)",
                criticalId,critical);
        }
        availability.invalidateAfterCommit();
        return result;
    }

    @PostMapping("/api/resources/campaigns")
    @ResponseStatus(HttpStatus.CREATED)
    @Transactional
    public Map<String, Object> createCampaign(@RequestBody CampaignInput input, @AuthenticationPrincipal Jwt jwt) {
        requireRole(jwt, "organisation");
        requireAccreditation(jwt);
        if (input.besoinId() == null || input.besoinId().isBlank() || input.quantiteCible() <= 0) badRequest();
        String id = UUID.randomUUID().toString();
        db.update("INSERT INTO campaign(id,owner_sub,need_id,target_quantity) VALUES (?,?,?,?)",
                id, jwt.getSubject(), input.besoinId(), input.quantiteCible());
        enqueue("campaign.launched","CampaignLaunched",id,Map.of("campaignId",id,
            "needId",input.besoinId(),"ownerSub",jwt.getSubject(),"targetQuantity",input.quantiteCible()));
        return db.queryForMap("SELECT * FROM campaign WHERE id=?", id);
    }

    @GetMapping("/api/resources/campaigns")
    public List<Map<String, Object>> campaigns() {
        return db.queryForList("SELECT * FROM campaign ORDER BY created_at DESC");
    }

    @PatchMapping("/api/resources/campaigns/{id}/status")
    public Map<String, Object> changeCampaignStatus(@PathVariable String id, @RequestBody StatusInput input,
                                                      @AuthenticationPrincipal Jwt jwt) {
        Map<String, Object> campaign = campaign(id);
        if (!jwt.getSubject().equals(campaign.get("owner_sub"))) forbidden();
        if (input.status() == null || !List.of("OPEN", "SUSPENDED", "CLOSED").contains(input.status())) badRequest();
        if ("CLOSED".equals(campaign.get("status")))
            throw new ResponseStatusException(HttpStatus.CONFLICT, "Campagne clôturée");
        db.update("UPDATE campaign SET status=? WHERE id=?", input.status(), id);
        return campaign(id);
    }

    @PostMapping("/api/resources/campaigns/{id}/donations")
    @ResponseStatus(HttpStatus.CREATED)
    @Transactional
    public Map<String, Object> donate(@PathVariable String id, @RequestBody DonationInput input,
                                       @RequestHeader(value = "Idempotency-Key", required = false) String key,
                                       @AuthenticationPrincipal Jwt jwt) {
        if (input.quantite() <= 0) badRequest();
        if (key != null && !key.isBlank()) {
            var existing = db.queryForList("SELECT * FROM donation WHERE donor_sub=? AND idempotency_key=?",
                    jwt.getSubject(), key);
            if (!existing.isEmpty()) return existing.get(0);
        }
        Map<String, Object> campaign = campaign(id);
        if (!"OPEN".equals(campaign.get("status")))
            throw new ResponseStatusException(HttpStatus.CONFLICT, "Campagne fermée");
        String donationId = UUID.randomUUID().toString();
        db.update("INSERT INTO donation(id,campaign_id,donor_sub,quantity,idempotency_key) VALUES (?,?,?,?,?)",
                donationId, id, jwt.getSubject(), input.quantite(), key);
        db.update("UPDATE campaign SET donated_quantity=donated_quantity+? WHERE id=?", input.quantite(), id);
        enqueue("donation.received","DonationReceived",donationId,Map.of("donationId",donationId,
            "campaignId",id,"donorSub",jwt.getSubject(),"ownerSub",campaign.get("owner_sub"),
            "quantity",input.quantite()));
        return db.queryForMap("SELECT * FROM donation WHERE id=?", donationId);
    }

    private void enqueue(String routingKey,String eventType,String aggregateId,Map<String,?> data) {
        String eventId=UUID.randomUUID().toString();
        Map<String,Object> event=Map.of("eventId",eventId,"eventType",eventType,
            "aggregateId",aggregateId,"correlationId",UUID.randomUUID().toString(),
            "occurredAt",Instant.now().toString(),"schemaVersion",1,"payload",data);
        try {
            db.update("INSERT INTO resource_outbox(id,routing_key,payload) VALUES (?,?,?)",
                eventId,routingKey,json.writeValueAsString(event));
        } catch (JsonProcessingException e) {
            throw new IllegalStateException("Événement invalide",e);
        }
    }

    @GetMapping("/internal/resources/facilities/nearby")
    public List<Map<String, Object>> nearby(@RequestParam double lon, @RequestParam double lat,
                                             @RequestParam double radiusKm) {
        if (Math.abs(lon) > 180 || Math.abs(lat) > 90 || radiusKm <= 0 || radiusKm > 1000) badRequest();
        return db.queryForList("SELECT id,name,zone,lon,lat FROM facility WHERE active=true").stream()
                .map(f -> Map.<String, Object>of("id", f.get("id"), "name", f.get("name"),
                        "zone", f.get("zone"), "lon", f.get("lon"), "lat", f.get("lat"),
                        "distanceKm", distanceKm(lon, lat, ((Number)f.get("lon")).doubleValue(),
                                ((Number)f.get("lat")).doubleValue()), "calculatedAt", Instant.now().toString()))
                .filter(f -> ((Double)f.get("distanceKm")) <= radiusKm)
                .sorted(Comparator.comparingDouble(f -> (Double)f.get("distanceKm"))).toList();
    }

    private void ownerOfFacility(String id, Jwt jwt) {
        var rows = db.queryForList("SELECT owner_sub FROM facility WHERE id=?", id);
        if (rows.isEmpty()) throw new ResponseStatusException(HttpStatus.NOT_FOUND, "Structure inconnue");
        if (!jwt.getSubject().equals(rows.get(0).get("owner_sub"))) forbidden();
    }

    private Map<String, Object> campaign(String id) {
        var rows = db.queryForList("SELECT * FROM campaign WHERE id=?", id);
        if (rows.isEmpty()) throw new ResponseStatusException(HttpStatus.NOT_FOUND, "Campagne inconnue");
        return rows.get(0);
    }

    private static double distanceKm(double aLon, double aLat, double bLon, double bLat) {
        double la = Math.toRadians(bLat-aLat), lo = Math.toRadians(bLon-aLon);
        double h = Math.pow(Math.sin(la/2), 2) + Math.cos(Math.toRadians(aLat))
                * Math.cos(Math.toRadians(bLat)) * Math.pow(Math.sin(lo/2), 2);
        return 6371 * 2 * Math.asin(Math.min(1, Math.sqrt(h)));
    }

    private static void badRequest() { throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Données invalides"); }
    private static void forbidden() { throw new ResponseStatusException(HttpStatus.FORBIDDEN, "Accès refusé"); }
    private static void requireRole(Jwt jwt, String role) {
        Object access = jwt.getClaim("realm_access");
        if (!(access instanceof Map<?,?> map) || !(map.get("roles") instanceof List<?> roles)
                || (!roles.contains(role) && !roles.contains("admin"))) forbidden();
    }
    /** OpenFeign + Eureka : 404 = pas d'habilitation (403) ; panne ou service absent = 503. */
    private void requireAccreditation(Jwt jwt) {
        try {
            accreditation.myHabilitation("Bearer "+jwt.getTokenValue());
        } catch (FeignException.NotFound e) {
            forbidden();
        } catch (RuntimeException e) {
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,"Accréditation indisponible",e);
        }
    }
}
