# Notification — travail de groupe

Service Spring Boot sur 8086, avec MongoDB, RabbitMQ et validation JWT Keycloak. Il conserve les préférences et notifications, permet de marquer une notification comme lue et consomme `MessageSent` depuis `sanad.messaging`, `AppointmentBooked` depuis `sanad.consultation`, `EmergencyAlertOpened` depuis `sanad.emergencies` et `StockCritical` depuis `sanad.resources`. Les événements contiennent le destinataire et les identifiants nécessaires, sans contenu privé du message. La déduplication utilise `eventId`.

Démarrer l'infrastructure commune, puis exécuter `.\mvnw.cmd spring-boot:run` dans ce dossier. Voir les [contrats REST](../../../Documentation/Contracts/rest-api.md).
