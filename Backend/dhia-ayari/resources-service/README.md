# Ressources & Approvisionnement — `resources-service`

**Responsable :** Dhia Ayari

Microservice Spring Boot (port **8084**) qui gère le catalogue de médicaments, les structures de santé, les stocks et leurs mouvements, les campagnes et les dons.

| Élément | Choix |
|---|---|
| Base | PostgreSQL `sanad_resources` (mouvements, dons et campagnes cohérents, verrou optimiste sur `Stock`) |
| Cache | Redis, disponibilité des médicaments pendant 30 secondes ; révision incrémentée après modification de structure, de médicament ou de stock |
| Communication | REST via le Gateway, appel REST borné vers Accréditation, RabbitMQ pour les stocks, campagnes et dons |
| Conception | `Documentation/Diagrams/uml/09-cu-ressources.png`, `10-classes-ressources.png` |
| Contrats | `Documentation/Contracts/rest-api.md`, `Documentation/Contracts/rabbitmq-events.md` |

## Lancer

Prérequis : JDK 17, PostgreSQL (base `sanad_resources` sur 5433), Redis (6379), RabbitMQ (5673), Keycloak et le service Accréditation.

```bash
./mvnw spring-boot:run
curl http://localhost:8084/api/resources/status
```

Le fichier `Backend/Infrastructure/compose.dev.yml` utilise ces ports par défaut.

Variables utiles : `POSTGRES_HOST`, `POSTGRES_PORT`, `DB_USER`, `DB_PASSWORD`, `REDIS_HOST`, `RABBITMQ_HOST`, `RABBITMQ_PORT`, `RABBITMQ_USER`, `RABBITMQ_PASSWORD`, `EUREKA_URL`, `KEYCLOAK_ISSUER`, `KEYCLOAK_AUDIENCE`.

État : API métier et contrôle des rôles opérationnels. Une mise à jour de stock écrit `StockUpdated` dans la même transaction PostgreSQL ; si la quantité atteint le seuil critique, elle écrit également `StockCritical`. Les créations de campagne et de don écrivent `CampaignLaunched` et `DonationReceived` dans l'outbox. Le publisher envoie ces événements à RabbitMQ avec confirmation. AI Service consomme les observations de stock ; Notification avertit la structure propriétaire en cas de stock critique ou de don. La recherche de disponibilité utilise Redis avec une durée de vie de 30 secondes et une invalidation après commit. PostgreSQL reste la source si Redis est indisponible.
