package tn.esprit.sanad.resources.web;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.doThrow;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

import com.fasterxml.jackson.databind.ObjectMapper;
import feign.FeignException;
import feign.Request;
import feign.Response;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.server.ResponseStatusException;
import tn.esprit.sanad.resources.MedicineAvailabilityCache;
import tn.esprit.sanad.resources.client.AccreditationClient;

/** Structures, médicaments et stocks ; PostgreSQL, Redis et Accréditation (OpenFeign) simulés. */
class ResourceControllerTest {
    private JdbcTemplate db;
    private MedicineAvailabilityCache cache;
    private AccreditationClient accreditation;
    private ResourceController controller;

    @BeforeEach
    void setUp() {
        db = mock(JdbcTemplate.class);
        cache = mock(MedicineAvailabilityCache.class);
        accreditation = mock(AccreditationClient.class);
        controller = new ResourceController(db, new ObjectMapper(), cache, accreditation);
    }

    static Jwt jwt(String sub, String... roles) {
        return Jwt.withTokenValue("jeton-" + sub).header("alg", "none").subject(sub)
            .claim("realm_access", Map.of("roles", List.of(roles))).build();
    }

    static FeignException feign(int status) {
        Request request = Request.create(Request.HttpMethod.GET, "http://accreditation/x", Map.of(), null,
            StandardCharsets.UTF_8, null);
        return FeignException.errorStatus("appel", Response.builder().status(status).reason("r")
            .request(request).headers(Map.of()).build());
    }

    static HttpStatus status(Runnable call) {
        return HttpStatus.valueOf(assertThrows(ResponseStatusException.class, call::run).getStatusCode().value());
    }

    private static final ResourceController.FacilityInput HOPITAL =
        new ResourceController.FacilityInput("Hôpital Test", "Tunis", 10.18, 36.8);

    @Test
    void unPatientNePeutPasCreerDeStructure() {
        assertEquals(HttpStatus.FORBIDDEN, status(() -> controller.createFacility(HOPITAL, jwt("p1", "patient"))));
        verifyNoInteractions(accreditation);
    }

    @Test
    void organisationNonAccrediteeRecoit403ViaFeign() {
        doThrow(feign(404)).when(accreditation).myHabilitation("Bearer jeton-org");
        assertEquals(HttpStatus.FORBIDDEN, status(() -> controller.createFacility(HOPITAL, jwt("org", "organisation"))));
        verify(db, never()).update(anyString(), any(Object[].class));
    }

    @Test
    void accreditationIndisponibleDonne503() {
        doThrow(new RuntimeException("aucune instance Eureka")).when(accreditation).myHabilitation("Bearer jeton-org");
        assertEquals(HttpStatus.SERVICE_UNAVAILABLE, status(() -> controller.createFacility(HOPITAL, jwt("org", "organisation"))));
    }

    @Test
    void coordonneesHorsLimitesRefusees() {
        assertEquals(HttpStatus.BAD_REQUEST, status(() -> controller.createFacility(
            new ResourceController.FacilityInput("H", "Tunis", 10, 95), jwt("org", "organisation"))));
    }

    @Test
    void structureCreeeEtCacheInvalide() {
        Map<String, Object> created = controller.createFacility(
            new ResourceController.FacilityInput("  Hôpital Test ", " Tunis ", 10.18, 36.8), jwt("org", "organisation"));
        assertEquals("Hôpital Test", created.get("name"));
        assertEquals("Tunis", created.get("zone"));
        verify(accreditation).myHabilitation("Bearer jeton-org");
        verify(cache).invalidateAfterCommit();
    }

    @Test
    void seulUnAdminAjouteUnMedicament() {
        assertEquals(HttpStatus.FORBIDDEN, status(() -> controller.createMedicine(
            new ResourceController.MedicineInput("INSUL100", "Insuline"), jwt("org", "organisation"))));
    }

    @Test
    void codeMedicamentInvalideRefuse() {
        assertEquals(HttpStatus.BAD_REQUEST, status(() -> controller.createMedicine(
            new ResourceController.MedicineInput("code avec espaces", "X"), jwt("adm", "admin"))));
    }

    @Test
    void rechercheTropLongueRefusee() {
        assertEquals(HttpStatus.BAD_REQUEST, status(() -> controller.medicines("x".repeat(101), "")));
    }

    @Test
    void rechercheServieDepuisLeCacheRedis() {
        List<Map<String, Object>> cached = List.of(Map.of("code", "INSUL100"));
        when(cache.revision()).thenReturn("7");
        when(cache.read("7", "insul", "")).thenReturn(cached);
        assertSame(cached, controller.medicines("insul", ""));
        verifyNoInteractions(db);
    }

    @Test
    void sansCacheLaRechercheInterrogePostgresPuisRemplitLeCache() {
        when(cache.revision()).thenReturn("7");
        when(cache.read("7", "insul", "tunis")).thenReturn(null); // absent de Redis
        List<Map<String, Object>> rows = List.of(Map.of("code", "INSUL100"));
        // Trois paramètres SQL : motif nom, motif code, motif zone.
        when(db.queryForList(anyString(), (Object) any(), (Object) any(), (Object) any())).thenReturn(rows);
        assertEquals(rows, controller.medicines("insul", "tunis"));
        verify(cache).write("7", "insul", "tunis", rows);
    }

    private void facilityOwnedBy(String owner) {
        when(db.queryForList("SELECT owner_sub FROM facility WHERE id=?", "f1"))
            .thenReturn(List.of(Map.of("owner_sub", owner)));
    }

    @Test
    void stockDUneStructureInconnueDonne404() {
        assertEquals(HttpStatus.NOT_FOUND, status(() -> controller.updateStock("f1", "INSUL100",
            new ResourceController.StockInput(5, 0, 2), jwt("org", "organisation"))));
    }

    @Test
    void seulLeProprietaireModifieLeStock() {
        facilityOwnedBy("autre-org");
        assertEquals(HttpStatus.FORBIDDEN, status(() -> controller.updateStock("f1", "INSUL100",
            new ResourceController.StockInput(5, 0, 2), jwt("org", "organisation"))));
    }

    @Test
    void mouvementDeStockNulRefuse() {
        facilityOwnedBy("org");
        assertEquals(HttpStatus.BAD_REQUEST, status(() -> controller.updateStock("f1", "INSUL100",
            new ResourceController.StockInput(0, 0, 2), jwt("org", "organisation"))));
    }

    @Test
    void medicamentInconnuDonne404() {
        facilityOwnedBy("org");
        when(db.queryForObject("SELECT count(*) FROM medicine WHERE code=?", Integer.class, "XXX")).thenReturn(0);
        assertEquals(HttpStatus.NOT_FOUND, status(() -> controller.updateStock("f1", "XXX",
            new ResourceController.StockInput(5, 0, 2), jwt("org", "organisation"))));
    }

    @Test
    void versionObsoleteOuStockInsuffisantDonne409() {
        facilityOwnedBy("org");
        when(db.queryForObject("SELECT count(*) FROM medicine WHERE code=?", Integer.class, "INSUL100")).thenReturn(1);
        // db.update renvoie 0 : la version ne correspond plus (verrou optimiste).
        assertEquals(HttpStatus.CONFLICT, status(() -> controller.updateStock("f1", "INSUL100",
            new ResourceController.StockInput(-5, 3, 2), jwt("org", "organisation"))));
    }
}
