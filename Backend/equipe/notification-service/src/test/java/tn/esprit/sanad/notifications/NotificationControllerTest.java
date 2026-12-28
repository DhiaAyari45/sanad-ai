package tn.esprit.sanad.notifications;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import java.util.List;
import java.util.Map;
import org.bson.Document;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.data.mongodb.core.MongoTemplate;
import org.springframework.data.mongodb.core.query.Query;
import org.springframework.http.HttpStatus;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.server.ResponseStatusException;

/** Notifications : accès, préférences et opt-out ; MongoDB simulé. */
class NotificationControllerTest {
    private MongoTemplate mongo;
    private NotificationController controller;

    @BeforeEach
    void setUp() {
        mongo = mock(MongoTemplate.class);
        controller = new NotificationController(mongo);
    }

    static Jwt jwt(String sub) {
        return Jwt.withTokenValue("t").header("alg", "none").subject(sub)
            .claim("realm_access", Map.of("roles", List.of("patient"))).build();
    }

    static HttpStatus status(Runnable call) {
        return HttpStatus.valueOf(assertThrows(ResponseStatusException.class, call::run).getStatusCode().value());
    }

    @Test
    void notificationInconnueDonne404() {
        assertEquals(HttpStatus.NOT_FOUND, status(() -> controller.one("n1", jwt("p1"))));
    }

    @Test
    void onNeLitPasLaNotificationDUnAutre() {
        when(mongo.findById("n1", Document.class, "notifications"))
            .thenReturn(new Document("_id", "n1").append("recipientSub", "p2"));
        assertEquals(HttpStatus.FORBIDDEN, status(() -> controller.one("n1", jwt("p1"))));
    }

    @Test
    void canalInconnuRefuse() {
        assertEquals(HttpStatus.BAD_REQUEST, status(() -> controller.preferences(
            new NotificationController.PreferenceInput("PIGEON", "fr", true), jwt("p1"))));
    }

    @Test
    void preferencesEnregistreesParUtilisateur() {
        Document p = controller.preferences(new NotificationController.PreferenceInput("EMAIL", "fr", false), jwt("p1"));
        assertEquals("p1", p.getString("_id"));
        verify(mongo).save(p, "preferences");
    }

    @Test
    void notificationCreeeAvecLEventIdCommeCle() {
        controller.createMessageNotification("evt-1", "p1", "conv-1");
        ArgumentCaptor<Document> saved = ArgumentCaptor.forClass(Document.class);
        verify(mongo).save(saved.capture(), eq("notifications"));
        assertEquals("evt-1", saved.getValue().getString("_id"));
        assertEquals("UNREAD", saved.getValue().getString("status"));
    }

    @Test
    void unUtilisateurDesinscritNeRecoitRien() {
        when(mongo.findById("p1", Document.class, "preferences")).thenReturn(new Document("_id", "p1").append("optIn", false));
        controller.createAppointmentNotification("evt-1", "p1", "a1");
        controller.createEmergencyNotification("evt-2", "p1", "al1");
        controller.createStockCriticalNotification("evt-3", "p1", "f1", "INSUL100", 2);
        controller.createDonationNotification("evt-4", "p1", "c1", "d1", 5);
        verify(mongo, never()).save(any(Document.class), eq("notifications"));
    }

    @Test
    void toutMarquerCommeLu() {
        when(mongo.find(any(Query.class), eq(Document.class), eq("notifications"))).thenReturn(List.of(
            new Document("_id", "n1").append("status", "UNREAD"), new Document("_id", "n2").append("status", "UNREAD")));
        assertEquals(2, controller.readAll(jwt("p1")).getInteger("updated"));
        verify(mongo, times(2)).save(any(Document.class), eq("notifications"));
    }
}
