package tn.esprit.sanad.notifications;

import java.nio.charset.StandardCharsets;
import org.bson.Document;
import org.springframework.amqp.core.Binding;
import org.springframework.amqp.core.BindingBuilder;
import org.springframework.amqp.core.Queue;
import org.springframework.amqp.core.TopicExchange;
import org.springframework.amqp.rabbit.annotation.RabbitListener;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.data.mongodb.core.MongoTemplate;
import org.springframework.data.mongodb.core.query.Criteria;
import org.springframework.data.mongodb.core.query.Query;
import org.springframework.stereotype.Component;

@Component
public class AppointmentEventConsumer {
    private final MongoTemplate mongo;
    private final NotificationController notifications;
    public AppointmentEventConsumer(MongoTemplate mongo,NotificationController notifications) {
        this.mongo=mongo; this.notifications=notifications;
    }

    @RabbitListener(queues="sanad.notifications.appointment-booked")
    public void onAppointment(byte[] body) {
        Document event=Document.parse(new String(body,StandardCharsets.UTF_8));
        if (!"AppointmentBooked".equals(event.getString("eventType"))) return;
        String eventId=event.getString("eventId");
        Document payload=event.get("payload",Document.class);
        if (eventId==null || payload==null || payload.getString("patientSub")==null
            || payload.getString("appointmentId")==null) return;
        if (mongo.exists(new Query(Criteria.where("_id").is(eventId)),"processed_events")) return;
        notifications.createAppointmentNotification(eventId,payload.getString("patientSub"),
            payload.getString("appointmentId"));
        mongo.insert(new Document("_id",eventId),"processed_events");
    }

    @Configuration
    static class RabbitConfiguration {
        @Bean TopicExchange consultationExchange() { return new TopicExchange("sanad.consultation",true,false); }
        @Bean Queue appointmentQueue() { return new Queue("sanad.notifications.appointment-booked",true); }
        @Bean Binding appointmentBinding(@Qualifier("appointmentQueue") Queue appointmentQueue,
                                         @Qualifier("consultationExchange") TopicExchange consultationExchange) {
            return BindingBuilder.bind(appointmentQueue).to(consultationExchange).with("appointment.booked");
        }
    }
}
