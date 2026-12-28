# RabbitMQ — messagerie privée

La messagerie utilise RabbitMQ pour signaler l'envoi d'un message. Le contrat général des échanges de tous les services est dans `rabbitmq-events.md`.

| Élément | Valeur |
|---|---|
| Échange durable | `sanad.messaging` (topic) |
| Clé de routage | `message.sent` |
| File durable | `sanad.messaging.message-sent` |
| Événement | `MessageSent`, `schemaVersion: 1` |
| Garantie | Publication après commit via outbox PostgreSQL ; livraison au moins une fois |

L'enveloppe JSON contient `eventId`, `eventType`, `aggregateId` (id de conversation), `correlationId`, `occurredAt`, `schemaVersion` et `payload` (`messageId`, `conversationId`, `recipientSub`). Le texte du message n'est pas publié. Notification consomme cet événement depuis sa propre file `sanad.notifications.message-sent` et utilise `eventId` pour ignorer les doublons.
