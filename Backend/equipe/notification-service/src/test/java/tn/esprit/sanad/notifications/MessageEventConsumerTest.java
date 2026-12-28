package tn.esprit.sanad.notifications;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import java.nio.charset.StandardCharsets;
import org.bson.Document;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.data.mongodb.core.MongoTemplate;
import org.springframework.data.mongodb.core.query.Query;

/** Consommateur RabbitMQ MessageSent : idempotence par eventId. */
class MessageEventConsumerTest {
    private MongoTemplate mongo;
    private NotificationController notifications;
    private MessageEventConsumer consumer;

    @BeforeEach
    void setUp() {
        mongo = mock(MongoTemplate.class);
        notifications = mock(NotificationController.class);
        consumer = new MessageEventConsumer(mongo, notifications);
    }

    private static byte[] event(String type, String eventId) {
        return ("{\"eventType\":\"" + type + "\",\"eventId\":\"" + eventId + "\","
            + "\"payload\":{\"recipientSub\":\"p1\",\"conversationId\":\"conv-1\"}}").getBytes(StandardCharsets.UTF_8);
    }

    @Test
    void unMessageEnvoyeCreeUneNotificationEtEstMarqueTraite() {
        consumer.onMessage(event("MessageSent", "evt-1"));
        verify(notifications).createMessageNotification("evt-1", "p1", "conv-1");
        verify(mongo).insert(new Document("_id", "evt-1"), "processed_events");
    }

    @Test
    void unEvenementDejaTraiteEstIgnore() {
        when(mongo.exists(any(Query.class), eq("processed_events"))).thenReturn(true);
        consumer.onMessage(event("MessageSent", "evt-1"));
        verify(notifications, never()).createMessageNotification(anyString(), anyString(), anyString());
    }

    @Test
    void unAutreTypeDEvenementEstIgnore() {
        consumer.onMessage(event("StockUpdated", "evt-2"));
        verify(notifications, never()).createMessageNotification(anyString(), anyString(), anyString());
        verify(mongo, never()).insert(any(Document.class), eq("processed_events"));
    }

    @Test
    void unEvenementSansDestinataireEstIgnore() {
        consumer.onMessage("{\"eventType\":\"MessageSent\",\"eventId\":\"e\",\"payload\":{}}".getBytes(StandardCharsets.UTF_8));
        verify(notifications, never()).createMessageNotification(anyString(), anyString(), anyString());
    }
}
