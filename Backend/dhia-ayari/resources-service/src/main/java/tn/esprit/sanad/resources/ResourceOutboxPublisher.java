package tn.esprit.sanad.resources;

import java.nio.charset.StandardCharsets;
import org.springframework.amqp.core.MessageBuilder;
import org.springframework.amqp.core.MessageDeliveryMode;
import org.springframework.amqp.core.TopicExchange;
import org.springframework.amqp.rabbit.core.RabbitTemplate;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

@Component
public class ResourceOutboxPublisher {
    private final JdbcTemplate db;
    private final RabbitTemplate rabbit;
    public ResourceOutboxPublisher(JdbcTemplate db,RabbitTemplate rabbit) { this.db=db; this.rabbit=rabbit; }

    @Scheduled(fixedDelayString="${sanad.outbox-delay-ms:2000}")
    public void publish() {
        var events=db.queryForList("SELECT id,routing_key,payload FROM resource_outbox "
            +"WHERE published_at IS NULL ORDER BY created_at LIMIT 50");
        for (var event:events) {
            try {
                rabbit.invoke(operations -> {
                    operations.send("sanad.resources",(String)event.get("routing_key"),
                        MessageBuilder.withBody(((String)event.get("payload")).getBytes(StandardCharsets.UTF_8))
                            .setContentType("application/json")
                            .setMessageId((String)event.get("id"))
                            .setDeliveryMode(MessageDeliveryMode.PERSISTENT).build());
                    operations.waitForConfirmsOrDie(5000);
                    return null;
                });
                db.update("UPDATE resource_outbox SET published_at=CURRENT_TIMESTAMP WHERE id=?",event.get("id"));
            } catch (Exception unavailable) { break; }
        }
    }

    @Configuration
    static class RabbitConfiguration {
        @Bean TopicExchange resourceExchange() { return new TopicExchange("sanad.resources",true,false); }
    }
}
