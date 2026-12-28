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
public class StockCriticalEventConsumer {
    private final MongoTemplate mongo;
    private final NotificationController notifications;
    public StockCriticalEventConsumer(MongoTemplate mongo,NotificationController notifications) {
        this.mongo=mongo; this.notifications=notifications;
    }

    @RabbitListener(queues="sanad.notifications.stock-critical")
    public void onStockCritical(byte[] body) {
        Document event=Document.parse(new String(body,StandardCharsets.UTF_8));
        if (!"StockCritical".equals(event.getString("eventType"))) return;
        String eventId=event.getString("eventId");
        Document payload=event.get("payload",Document.class);
        if (eventId==null || payload==null || payload.getString("ownerSub")==null
            || payload.getString("structureId")==null || payload.getString("codeMedicament")==null
            || payload.getInteger("quantite")==null) return;
        if (mongo.exists(new Query(Criteria.where("_id").is(eventId)),"processed_events")) return;
        notifications.createStockCriticalNotification(eventId,payload.getString("ownerSub"),
            payload.getString("structureId"),payload.getString("codeMedicament"),
            payload.getInteger("quantite"));
        mongo.insert(new Document("_id",eventId),"processed_events");
    }

    @Configuration
    static class RabbitConfiguration {
        @Bean TopicExchange resourcesExchange() { return new TopicExchange("sanad.resources",true,false); }
        @Bean Queue stockCriticalQueue() { return new Queue("sanad.notifications.stock-critical",true); }
        @Bean Binding stockCriticalBinding(@Qualifier("stockCriticalQueue") Queue stockCriticalQueue,
                                            @Qualifier("resourcesExchange") TopicExchange resourcesExchange) {
            return BindingBuilder.bind(stockCriticalQueue).to(resourcesExchange).with("stock.critical");
        }
    }
}
