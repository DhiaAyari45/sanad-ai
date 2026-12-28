# Échanges et événements RabbitMQ

Tous les microservices de Sanad AI utilisent RabbitMQ pour les faits métier asynchrones. Chaque contexte publie dans un échange `topic` durable `sanad.<contexte>`. Chaque consommateur déclare sa propre file durable, liée aux clés de routage qui l'intéressent. Les services gardent leurs transactions et leurs bases privées.

## Échanges

| Échange | Producteur | Exemples de clés de routage |
|---|---|---|
| `sanad.identity` | Connecteur d'événements Keycloak (prévu) | `user.registered` |
| `sanad.accreditation` | Accréditation & Habilitation | `professional.verified`, `consent.revoked` |
| `sanad.consultation` | Consultation | `appointment.booked`, `prescription.issued` |
| `sanad.records` | Dossier médical | `allergy.conflict` |
| `sanad.resources` | Ressources & Approvisionnement | `stock.updated`, `campaign.launched` |
| `sanad.emergencies` | Urgences & Coordination terrain | `alert.opened`, `resource.requested` |
| `sanad.ai` | AI Service | `triage.critical`, `document.analysed` |
| `sanad.notifications` | Notification | `notification.delivered`, `notification.failed` |
| `sanad.messaging` | Messagerie privée | `message.sent` |

Les échanges `sanad.messaging`, `sanad.resources`, `sanad.consultation` et `sanad.emergencies` sont opérationnels. Notification déclare les files `sanad.notifications.message-sent`, `sanad.notifications.appointment-booked`, `sanad.notifications.alert-opened`, `sanad.notifications.stock-critical` et `sanad.notifications.donation-received` ; Dossier médical déclare `sanad.records.prescription-issued` ; AI Service déclare `sanad.ai.stock-updated`. Les autres lignes du tableau définissent des noms prévus, sans implémentation à ce stade.

## Événements livrés et prévus

| Producteur | Événement | Consommateurs | Effet prévu |
|---|---|---|---|
| Keycloak | `UserRegistered` | Accréditation, Notification | Dossier de vérification ; bienvenue |
| Accréditation | `ProfessionalVerified` | Consultation, Ressources, Urgences, Notification | Projections d'habilitation |
| Accréditation | `HabilitationChanged` | Consultation, Ressources, Urgences | Suspension, révocation, expiration |
| Accréditation | `HabilitationExpiring` | Notification | Relance à J-30 |
| Accréditation | `ConsentGranted` / `ConsentRevoked` | Dossier médical, AI Service | Projections de consentement |
| Accréditation | `DocumentAnalysisRequested` | AI Service | Pré-analyse OCR |
| AI Service | `DocumentAnalysed` | Accréditation | Résultat OCR |
| AI Service | `TriageCritical` | Consultation, Urgences, Notification | Créneau prioritaire, alerte |
| Consultation | `AppointmentBooked` **livré** | Notification **livré** | Confirmation au patient |
| Consultation | `PrescriptionIssued` **livré** | Dossier médical **livré** ; Ressources et AI Service prévus | Archivage dans le dossier avec lecture consentie ; stock et prévision prévus |
| Consultation | `ConsultationIncidentReported` | Audit | Trace de l'incident |
| Dossier médical | `AllergyConflict` | Consultation | Révision de l'ordonnance |
| Ressources | `StockUpdated` **livré** | AI Service **livré** | Observation de stock utilisée par la prévision simple |
| Ressources | `StockCritical` **livré** | Notification **livré** ; Urgences et AI Service prévus | Alerte à la structure propriétaire |
| Urgences | `ResourceRequested` | Ressources | Campagne éligible |
| Ressources | `CampaignLaunched` **publié** | Notification prévue | Appel aux donateurs |
| Ressources | `DonationReceived` **livré** | Notification **livré** ; AI Service prévu | Avis au propriétaire de la campagne ; série de stock prévue |
| Ressources | `StockReplenished` | Urgences, AI Service, Notification | Disponibilité signalée |
| Urgences | `EmergencyAlertOpened` **livré** | Notification **livré** | Alerte au patient concerné ; diffusion aux donneurs prévue |
| Notification | `NotificationDelivered` / `NotificationFailed` | Urgences | Suivi et escalade |
| Messagerie | `MessageSent` **livré** | Notification **livré** | Alerte sans contenu privé |

## Enveloppe et livraison

Chaque événement contient `eventId` (UUID), `eventType`, `aggregateId`, `correlationId` (UUID), `occurredAt` (ISO-8601), `schemaVersion` et `payload`. L'exemple [`ProfessionalVerified.json`](events/ProfessionalVerified.json) montre le format. Le contenu privé des messages ne figure pas dans le `payload`.

- Écrire l'événement dans une outbox avec la transaction métier, puis publier avec confirmation RabbitMQ.
- Livraison au moins une fois : chaque consommateur déduplique par `eventId` et ignore une version de projection plus ancienne.
- Une reprise bornée et une file d'échec par consommateur restent à réaliser pour une exploitation en production.
- Ajouter des champs optionnels sans changer `schemaVersion` ; incrémenter la version pour tout changement incompatible.
