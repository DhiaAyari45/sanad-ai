# Architecture locale — Sanad AI

```mermaid
flowchart TB
  U[Utilisateurs] --> FE[Angular PWA :4200]
  FE -->|OIDC PKCE| KC[Keycloak :8180]
  FE -->|REST + JWT| GW[Spring Cloud Gateway :8080]
  GW --> ACC[Accréditation :8081]
  GW --> CON[Consultation :8082]
  GW --> DOS[Dossier médical :8083]
  GW --> RES[Ressources :8084]
  GW --> URG[Urgences :8085]
  GW --> NOT[Notification :8086]
  GW --> MSG[Messagerie :8087]
  GW --> AI[AI Service :8000]
  CON -->|vérification habilitation| ACC
  CON -->|historique autorisé| DOS
  RES -->|vérification habilitation| ACC
  DOS -->|vérification consentement| ACC
  MSG -->|MessageSent, outbox| MQ[RabbitMQ]
  MQ --> NOT
  CON -->|AppointmentBooked, outbox| MQ
  URG -->|EmergencyAlertOpened, événement persistant| MQ
  RES -->|StockUpdated, outbox| MQ
  RES -->|StockCritical, outbox| MQ
  MQ --> AI
  ACC --- P1[(PostgreSQL + MinIO)]
  CON --- P2[(PostgreSQL)]
  DOS --- M1[(MongoDB)]
  RES --- P3[(PostgreSQL)]
  URG --- M2[(MongoDB)]
  NOT --- M3[(MongoDB)]
  MSG --- P4[(PostgreSQL)]
  AI --- P5[(PostgreSQL)]
  EU[Eureka :8761] -.-> GW
  CS[Config Server :8888] -.-> RES
  CS -.-> MSG
```

Le frontend et les services applicatifs tournent sur l'hôte ; Docker Compose fournit les bases, RabbitMQ, Keycloak, MinIO, Redis et Qdrant. Chaque service possède ses données. Le Gateway vérifie les JWT et ne route pas `/internal/**`. Les routes internes sont réservées aux appels entre services et protégées par les services concernés.

Les cinq flux RabbitMQ opérationnels sont `MessageSent`, `AppointmentBooked`, `EmergencyAlertOpened` et `StockCritical` vers Notification, puis `StockUpdated` vers AI Service. Les autres échanges décrits dans les [contrats d'événements](../Contracts/rabbitmq-events.md) représentent la cible de conception. Redis et Qdrant sont provisionnés mais ne participent pas au parcours testé. Les autres appels directs envisagés dans la conception ne sont pas encore câblés.
