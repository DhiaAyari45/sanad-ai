package tn.esprit.sanad.notifications;

import java.nio.charset.StandardCharsets;
import org.bson.Document;
import org.springframework.amqp.core.Binding;
import org.springframework.amqp.core.BindingBuilder;
import org.springframework.amqp.core.Queue;
import org.springframework.amqp.rabbit.annotation.RabbitListener;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.data.mongodb.core.MongoTemplate;
import org.springframework.data.mongodb.core.query.Criteria;
import org.springframework.data.mongodb.core.query.Query;
import org.springframework.stereotype.Component;

@Component
public class DonationEventConsumer {
    private final MongoTemplate mongo;
    private final NotificationController notifications;
    public DonationEventConsumer(MongoTemplate mongo,NotificationController notifications) {
        this.mongo=mongo; this.notifications=notifications;
    }

    @RabbitListener(queues="sanad.notifications.donation-received")
    public void onDonation(byte[] body) {
        Document event=Document.parse(new String(body,StandardCharsets.UTF_8));
        if (!"DonationReceived".equals(event.getString("eventType"))) return;
        String eventId=event.getString("eventId");
        Document payload=event.get("payload",Document.class);
        if (eventId==null || payload==null || payload.getString("ownerSub")==null
            || payload.getString("campaignId")==null || payload.getString("donationId")==null
            || payload.getInteger("quantity")==null) return;
        if (mongo.exists(new Query(Criteria.where("_id").is(eventId)),"processed_events")) return;
        notifications.createDonationNotification(eventId,payload.getString("ownerSub"),
            payload.getString("campaignId"),payload.getString("donationId"),
            payload.getInteger("quantity"));
        mongo.insert(new Document("_id",eventId),"processed_events");
    }

    @Configuration
    static class RabbitConfiguration {
        @Bean Queue donationReceivedQueue() { return new Queue("sanad.notifications.donation-received",true); }
        @Bean Binding donationReceivedBinding(@Qualifier("donationReceivedQueue") Queue queue,
                                                @Qualifier("resourcesExchange") org.springframework.amqp.core.TopicExchange exchange) {
            return BindingBuilder.bind(queue).to(exchange).with("donation.received");
        }
    }
}
