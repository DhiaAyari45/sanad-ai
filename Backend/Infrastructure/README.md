# Infrastructure locale

Depuis la racine du dépôt :

```powershell
Copy-Item Backend/Infrastructure/.env.example Backend/Infrastructure/.env   # une seule fois, puis adapter les secrets
docker compose --env-file Backend/Infrastructure/.env -f Backend/Infrastructure/compose.dev.yml up -d
docker compose --env-file Backend/Infrastructure/.env -f Backend/Infrastructure/compose.dev.yml ps
```

`scripts/start-local.ps1` crée `.env` automatiquement (avec un secret de service aléatoire) et transmet les secrets aux services.

| Composant | Adresse locale |
|---|---|
| PostgreSQL Messagerie | `localhost:5432` |
| PostgreSQL Ressources | `localhost:5433` |
| PostgreSQL Consultation | `localhost:5434` |
| PostgreSQL Accréditation | `localhost:5435` |
| PostgreSQL IA | `localhost:5436` |
| MongoDB | `localhost:27017` |
| Redis | `localhost:6379` |
| RabbitMQ AMQP / administration | `localhost:5673` / `http://localhost:15673` |
| Keycloak | `http://localhost:8180` |
| MinIO API / console | `localhost:9000` / `http://localhost:19001` |
| Qdrant | `http://localhost:6333` |

## Secrets

Le Compose ne contient plus aucun mot de passe : chaque valeur vient de `Backend/Infrastructure/.env`, ignoré par Git, et Compose refuse de démarrer si une variable manque. `.env.example` sert de modèle et ne contient que des valeurs de développement.

## Sécurité Keycloak (realm `sanad`)

| Élément | Réglage |
|---|---|
| `sanad-web` | client public, Authorization Code avec **PKCE S256 imposé**, flux implicite et mot de passe direct désactivés |
| `sanad-api` | audience exigée par le Gateway et chaque microservice |
| `sanad-internal` | client confidentiel (client credentials), compte de service avec le rôle `service`, pour les appels `/internal/**` |
| Connexion | protection brute force : blocage temporaire après 5 échecs (60 s, jusqu'à 15 min) |
| Mots de passe | 12 caractères minimum, une minuscule, un chiffre, un caractère spécial, différent de l'identifiant et de l'e-mail |
| Sessions | jeton d'accès 5 min, session inactive 30 min, session max 10 h, refresh token à usage unique |

Le realm est importé au premier démarrage uniquement. Pour un Keycloak déjà initialisé, appliquer les modifications depuis la console d'administration (ou supprimer le volume `keycloak_data`, ce qui efface aussi les comptes).

## Appels de service à service

Les chemins `/internal/**` ne sont pas routés par le Gateway et exigent, dans chaque service, le rôle de realm `service`. Un service appelant obtient un jeton `sanad-internal` (client credentials, mis en cache) et transmet l'utilisateur concerné en paramètre (`beneficiaireSub`) ; le service appelé vérifie lui-même le consentement. Les services Java sont lancés avec `server.address=127.0.0.1` : ils ne sont pas joignables depuis le réseau, seul le Gateway sert de point d'entrée.

Les services applicatifs tournent sur l'hôte, pas dans ce Compose. Démarrer Config Server (8888) et Eureka (8761), puis les services Java sur 8080–8087 et l'IA sur 8000. Les dossiers et commandes sont indiqués dans le [README principal](../../README.md).

Messagerie publie `MessageSent` dans `sanad.messaging`, Consultation publie `AppointmentBooked` dans `sanad.consultation`, et Urgences publie `EmergencyAlertOpened` dans `sanad.emergencies`. Ressources publie `StockUpdated` et `StockCritical` dans `sanad.resources`. Notification consomme les événements de message, rendez-vous, alerte et stock critique ; l'IA consomme les observations de stock. Les publications PostgreSQL utilisent une outbox ; l'alerte d'urgence porte son événement dans le document MongoDB. Les files RabbitMQ sont durables et les consommateurs dédupliquent par `eventId`.
