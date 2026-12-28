package tn.esprit.sanad.notifications;

import java.time.Instant;
import java.util.List;
import org.bson.Document;
import org.springframework.data.mongodb.core.MongoTemplate;
import org.springframework.data.mongodb.core.query.Criteria;
import org.springframework.data.mongodb.core.query.Query;
import org.springframework.http.HttpStatus;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;

@RestController
public class NotificationController {
    private final MongoTemplate mongo;
    public NotificationController(MongoTemplate mongo) { this.mongo = mongo; }
    public record PreferenceInput(String canalPrefere, String langue, boolean optIn) {}

    @GetMapping("/api/notifications/me")
    public List<Document> mine(@AuthenticationPrincipal Jwt jwt) {
        return mongo.find(new Query(Criteria.where("recipientSub").is(jwt.getSubject())),Document.class,"notifications");
    }

    @GetMapping("/api/notifications/{id}")
    public Document one(@PathVariable String id,@AuthenticationPrincipal Jwt jwt) {
        Document n=mongo.findById(id,Document.class,"notifications");
        if (n==null) throw new ResponseStatusException(HttpStatus.NOT_FOUND,"Notification inconnue");
        if (!jwt.getSubject().equals(n.getString("recipientSub")))
            throw new ResponseStatusException(HttpStatus.FORBIDDEN,"Accès refusé");
        return n;
    }

    @PutMapping("/api/notifications/preferences")
    public Document preferences(@RequestBody PreferenceInput input,@AuthenticationPrincipal Jwt jwt) {
        if (input.canalPrefere()==null || !List.of("IN_APP","EMAIL").contains(input.canalPrefere())
            || input.langue()==null || input.langue().isBlank())
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST,"Préférences invalides");
        Document p=new Document("_id",jwt.getSubject()).append("canalPrefere",input.canalPrefere())
            .append("langue",input.langue()).append("optIn",input.optIn())
            .append("updatedAt",Instant.now().toString());
        mongo.save(p,"preferences"); return p;
    }

    @PostMapping("/api/notifications/me/read-all")
    public Document readAll(@AuthenticationPrincipal Jwt jwt) {
        var notifications=mine(jwt);
        for (Document n:notifications) {
            n.put("status","READ"); mongo.save(n,"notifications");
        }
        return new Document("updated",notifications.size());
    }

    public void createMessageNotification(String eventId,String recipientSub,String conversationId) {
        Document preferences=mongo.findById(recipientSub,Document.class,"preferences");
        if (preferences!=null && !preferences.getBoolean("optIn",true)) return;
        Document n=new Document("_id",eventId).append("eventId",eventId)
            .append("recipientSub",recipientSub).append("title","Nouveau message")
            .append("conversationId",conversationId).append("status","UNREAD")
            .append("createdAt",Instant.now().toString());
        mongo.save(n,"notifications");
    }

    public void createAppointmentNotification(String eventId,String patientSub,String appointmentId) {
        Document preferences=mongo.findById(patientSub,Document.class,"preferences");
        if (preferences!=null && !preferences.getBoolean("optIn",true)) return;
        Document notification=new Document("_id",eventId).append("eventId",eventId)
            .append("recipientSub",patientSub).append("title","Rendez-vous confirmé")
            .append("appointmentId",appointmentId).append("status","UNREAD")
            .append("createdAt",Instant.now().toString());
        mongo.save(notification,"notifications");
    }

    public void createEmergencyNotification(String eventId,String patientSub,String alertId) {
        Document preferences=mongo.findById(patientSub,Document.class,"preferences");
        if (preferences!=null && !preferences.getBoolean("optIn",true)) return;
        Document notification=new Document("_id",eventId).append("eventId",eventId)
            .append("recipientSub",patientSub).append("title","Nouvelle alerte d'urgence")
            .append("alertId",alertId).append("status","UNREAD")
            .append("createdAt",Instant.now().toString());
        mongo.save(notification,"notifications");
    }

    public void createStockCriticalNotification(String eventId,String ownerSub,String facilityId,
                                                String medicineCode,int quantity) {
        Document preferences=mongo.findById(ownerSub,Document.class,"preferences");
        if (preferences!=null && !preferences.getBoolean("optIn",true)) return;
        Document notification=new Document("_id",eventId).append("eventId",eventId)
            .append("recipientSub",ownerSub).append("title","Stock critique")
            .append("facilityId",facilityId).append("medicineCode",medicineCode)
            .append("quantity",quantity).append("status","UNREAD")
            .append("createdAt",Instant.now().toString());
        mongo.save(notification,"notifications");
    }

    public void createDonationNotification(String eventId,String ownerSub,String campaignId,
                                           String donationId,int quantity) {
        Document preferences=mongo.findById(ownerSub,Document.class,"preferences");
        if (preferences!=null && !preferences.getBoolean("optIn",true)) return;
        Document notification=new Document("_id",eventId).append("eventId",eventId)
            .append("recipientSub",ownerSub).append("title","Don reçu pour votre campagne")
            .append("campaignId",campaignId).append("donationId",donationId)
            .append("quantity",quantity).append("status","UNREAD")
            .append("createdAt",Instant.now().toString());
        mongo.save(notification,"notifications");
    }
}
