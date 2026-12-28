package tn.esprit.sanad.notifications;

import java.nio.charset.StandardCharsets;
import org.bson.Document;
import org.springframework.amqp.core.Binding;
import org.springframework.amqp.core.BindingBuilder;
import org.springframework.amqp.core.Queue;
import org.springframework.amqp.core.TopicExchange;
import org.springframework.amqp.rabbit.annotation.RabbitListener;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.data.mongodb.core.MongoTemplate;
import org.springframework.data.mongodb.core.query.Criteria;
import org.springframework.data.mongodb.core.query.Query;
import org.springframework.stereotype.Component;

@Component
public class EmergencyEventConsumer {
    private final MongoTemplate mongo;
    private final NotificationController notifications;
    public EmergencyEventConsumer(MongoTemplate mongo,NotificationController notifications) {
        this.mongo=mongo; this.notifications=notifications;
    }

    @RabbitListener(queues="sanad.notifications.alert-opened")
    public void onAlert(byte[] body) {
        Document event=Document.parse(new String(body,StandardCharsets.UTF_8));
        if (!"EmergencyAlertOpened".equals(event.getString("eventType"))) return;
        String eventId=event.getString("eventId");
        Document payload=event.get("payload",Document.class);
        if (eventId==null || payload==null || payload.getString("patientSub")==null
            || payload.getString("alertId")==null) return;
        if (mongo.exists(new Query(Criteria.where("_id").is(eventId)),"processed_events")) return;
        notifications.createEmergencyNotification(eventId,payload.getString("patientSub"),
            payload.getString("alertId"));
        mongo.insert(new Document("_id",eventId),"processed_events");
    }

    @Configuration
    static class RabbitConfiguration {
        @Bean TopicExchange emergencyExchange() { return new TopicExchange("sanad.emergencies",true,false); }
        @Bean Queue alertQueue() { return new Queue("sanad.notifications.alert-opened",true); }
        @Bean Binding alertBinding(@Qualifier("alertQueue") Queue alertQueue,
                                   @Qualifier("emergencyExchange") TopicExchange emergencyExchange) {
            return BindingBuilder.bind(alertQueue).to(emergencyExchange).with("alert.opened");
        }
    }
}
