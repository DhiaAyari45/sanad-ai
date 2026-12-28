package tn.esprit.sanad.notifications;

import java.time.Instant;
import java.util.Map;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class StatusController {
    @GetMapping("/api/notifications/status")
    public Map<String, String> status() {
        return Map.of("service", "notification-service", "status", "UP", "timestamp", Instant.now().toString());
    }
}
