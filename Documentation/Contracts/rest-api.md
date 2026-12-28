# Contrats REST

Ce document est le contrat de conception. Le parcours opérationnel vérifié est décrit dans le [README principal](../../README.md) et dans `scripts/e2e_smoke.py`. Certains enrichissements mentionnés ci-dessous (cache Redis, Jitsi hébergé, RAG Qdrant, événements métiers supplémentaires et replis Resilience4j) restent prévus et ne doivent pas être considérés comme livrés.

**Communication synchrone (livrée)** : tous les microservices s'enregistrent dans Eureka. Le Gateway route en `lb://<nom-service>` et les appels de service à service passent par des clients OpenFeign résolus par Eureka :

| Appelant | Client Feign | Cible | Usage |
|---|---|---|---|
| resources-service | `AccreditationClient` | accreditation-service `GET /api/accreditation/habilitations/me` | organisation accréditée avant d'écrire |
| consultation-service | `AccreditationClient` | accreditation-service `GET /api/accreditation/habilitations/me` | praticien accrédité avant de publier un créneau |
| consultation-service | `RecordsClient` | medical-record-service `GET /internal/records/{patientSub}/history` | historique pendant la téléconsultation (repli : `historyAvailable=false`) |
| medical-record-service | `AccreditationClient` | accreditation-service `GET /internal/accreditation/consents/check` | consentement du patient |

Délais Feign : connexion et lecture de 2 s. Une panne de la cible donne 503, sauf pour l'historique, qui se dégrade sans bloquer la consultation.

Conventions communes :

- Routes métier en JSON ; erreurs en `application/problem+json`.
- `401` authentification, `403` autorisation, `404` ressource absente, `409` conflit (version obsolète, doublon, créneau déjà pris).
- Les utilisateurs sont identifiés par leur `sub` Keycloak (`patientSub`, `praticienSub`, …), toujours lu dans le JWT pour l'appelant ; les ressources internes par UUID.
- Les créations rejouables acceptent un en-tête `Idempotency-Key`.
- Les chemins `/internal/**` sont réservés aux clients de service (scope `service`) et ne sont jamais exposés par le Gateway.
- Chaque service expose `GET /api/<contexte>/status` (200 si joignable), utilisé par la PWA de démonstration.

## Accréditation & Habilitation — `accreditation-service` (8081) · PostgreSQL · MinIO

| Méthode et URI | Données et droits | Codes |
|---|---|---|
| `POST /api/accreditation/dossiers` | Ouvre le dossier de vérification de l'appelant (`categorie`) | 201, 400, 409 |
| `GET /api/accreditation/dossiers` | Liste les dossiers de l'appelant, ou les 100 dossiers récents pour l'administrateur | 200 |
| `POST /api/accreditation/dossiers/{id}/justificatifs` | Pièce (multipart) stockée chiffrée dans MinIO, praticien / organisation propriétaire | 201, 400, 403, 404 |
| `GET /api/accreditation/dossiers/{id}/justificatifs/{documentId}/download` | Pièce déchiffrée à la demande du propriétaire ou de l'administrateur ; réponse en pièce jointe sans cache | 200, 403, 404, 503 |
| `POST /api/accreditation/dossiers/{id}/justificatifs/{documentId}/analyze` | Analyse à la demande par le propriétaire ou l'administrateur : texte, PDF avec texte ou OCR image/PDF scanné ; renvoie `method`, `analysisText`, `reviewRequired`, sans conserver le texte extrait | 200, 400, 403, 404, 503 |
| `GET /api/accreditation/dossiers/{id}` | Dossier et métadonnées des pièces — propriétaire ou administrateur | 200, 403, 404 |
| `POST /api/accreditation/dossiers/{id}/decisions` | Verdict et motif, administrateur ; crée ou refuse l'habilitation | 201, 400, 403, 404, 409 |
| `PATCH /api/accreditation/habilitations/{id}` | Actes autorisés, renouvellement, suspension, révocation — administrateur | 200, 400, 403, 404, 409 |
| `GET /api/accreditation/habilitations/me` | Habilitation active de l'appelant | 200, 404 |
| `POST /api/accreditation/consents` | `beneficiaireSub`, `portee` — patient | 201, 400, 409 |
| `DELETE /api/accreditation/consents/{id}` | Révocation par le patient | 204, 403, 404 |
| `GET /internal/accreditation/contacts/{acteurSub}` | Langue et coordonnées minimales pour Notification | 200, 403, 404 |

## Consultation — `consultation-service` (8082) · PostgreSQL · Jitsi

| Méthode et URI | Données et droits | Codes |
|---|---|---|
| `POST /api/consultations/slots` | Créneau (`debut`, `fin`), praticien habilité (`PraticienHabiliteCache`) | 201, 400, 403, 409 |
| `GET /api/consultations/slots?praticienSub=&from=` | Créneaux disponibles | 200, 400 |
| `POST /api/consultations/appointments` | `creneauId`, `patientSub` du JWT, `Idempotency-Key` | 201, 400, 403, 409 |
| `DELETE /api/consultations/appointments/{id}` | Annulation avec motif, patient ou praticien | 204, 403, 404, 409 |
| `POST /api/consultations/appointments/{id}/session` | Ouvre la session et crée son lien Jitsi ; l'historique se demande séparément | 201, 403, 404, 409 |
| `GET /api/consultations/sessions/{id}/history` | Historique du patient pour le praticien de la session ; requiert le consentement `HISTORIQUE`. Retourne `historyAvailable: false` avec un motif si le dossier ou le service est indisponible | 200, 403, 404 |
| `POST /api/consultations/sessions/{id}/messages` | Message de chat | 201, 400, 403, 404 |
| `POST /api/consultations/sessions/{id}/incidents` | Signalement d'incident | 201, 400, 403, 404 |
| `POST /api/consultations/sessions/{id}/prescriptions` | Lignes (`codeMedicament`, `quantite`, `instructions`), praticien autorisé | 201, 400, 403, 409 |

## Dossier médical — `medical-record-service` (8083) · MongoDB · MinIO

| Méthode et URI | Données et droits | Codes |
|---|---|---|
| `GET /api/records/{patientSub}` | Dossier : patient lui-même ou bénéficiaire d'un consentement actif ; lecture tracée (`JournalAcces`) | 200, 403, 404 |
| `GET /api/records/{patientSub}/prescriptions` | Ordonnances projetées depuis `PrescriptionIssued` : patient ou praticien avec consentement `DOSSIER` ; lecture tracée | 200, 403 |
| `GET /api/records/{patientSub}/access-log` | Journal des lectures, patient | 200, 403, 404 |
| `GET /internal/records/{patientSub}/history` | Historique filtré pour Consultation | 200, 403, 404 |
| `GET /internal/records/{patientSub}/blood-group` | Groupe sanguin pour une alerte autorisée (Urgences) | 200, 403, 404 |
| `GET /internal/records/{patientSub}/ai-context` | Contexte minimal pour le RAG si `CONTEXTE_IA` consenti | 200, 403, 404 |

## Ressources & Approvisionnement — `resource-service` (8084) · PostgreSQL · Redis

| Méthode et URI | Données et droits | Codes |
|---|---|---|
| `GET /api/resources/medicines?q=&zone=` | Disponibilité datée (lecture Redis `DisponibiliteCache`) | 200, 400 |
| `PATCH /api/resources/structures/{id}/stocks/{codeMedicament}` | `delta`, `version`, `seuilCritique` — structure de santé propriétaire | 200, 400, 403, 404, 409 |
| `POST /api/resources/campaigns` | Campagne (`besoinId`, `quantiteCible`), ONG accréditée (`AccreditationOrganisationCache`) | 201, 400, 403 |
| `PATCH /api/resources/campaigns/{id}/status` | Ouvrir, suspendre, clore — ONG propriétaire | 200, 403, 404, 409 |
| `POST /api/resources/campaigns/{id}/donations` | `quantite`, `Idempotency-Key` — donateur | 201, 400, 404, 409 |
| `GET /internal/resources/facilities/nearby?lon=&lat=&radiusKm=` | Structures actives proches, avec date de calcul (Urgences) | 200, 400, 403 |

## Urgences & Coordination terrain — `emergency-service` (8085) · MongoDB 2dsphere

| Méthode et URI | Données et droits | Codes |
|---|---|---|
| `POST /api/emergencies/alerts` | Position GeoJSON `[lon, lat]`, priorité, `patientSub` — coordinateur | 201, 400, 403, 409 |
| `PATCH /api/emergencies/alerts/{id}` | Priorité ou statut (transition autorisée, `version`) | 200, 403, 404, 409 |
| `GET /api/emergencies/alerts/{id}/matches` | Appariements ordonnés par rang | 200, 403, 404 |
| `POST /api/emergencies/alerts/{id}/needs` | Besoin (`codeMedicament`, `quantite`) → `ResourceRequested` | 201, 400, 403, 404 |
| `POST /api/emergencies/alerts/{id}/interventions` | Intervention et structure affectée | 201, 400, 403, 404 |
| `PUT /api/emergencies/donors/me` | Position, groupe sanguin, disponibilité — donneur | 200, 400 |

## AI Service — `ai-service` (8000) · FastAPI · PostgreSQL · Qdrant

| Méthode et URI | Données et droits | Codes |
|---|---|---|
| `POST /api/ai/triages` | Symptômes, `patientSub` du JWT | 202, 400, 403 |
| `GET /api/ai/triages/{id}` | Statut et proposition d'orientation (patient, praticien) | 200, 403, 404 |
| `POST /internal/ai/summaries` | Contexte autorisé de consultation (Consultation) | 200, 400, 503 |
| `GET /api/ai/shortage-forecasts?codeMedicament=&structureId=` | Prévision datée de rupture | 200, 400, 404 |

## Notification — `notification-service` (8086) · MongoDB · Redis

| Méthode et URI | Données et droits | Codes |
|---|---|---|
| `GET /api/notifications/me` | Notifications du destinataire connecté | 200 |
| `GET /api/notifications/{id}` | Statut et tentatives d'un envoi accessible au destinataire | 200, 403, 404 |
| `PUT /api/notifications/preferences` | `canalPrefere`, `langue`, `optIn` | 200, 400 |

## Messagerie privée — `messaging-service` (8087) · PostgreSQL

Ce service gère les échanges privés entre deux utilisateurs. Le `sub` de l'expéditeur vient du JWT ; seul un participant peut accéder aux messages d'une conversation. Le chat lié à une consultation reste dans `consultation-service`.

| Méthode et URI | Données et droits | Codes |
|---|---|---|
| `POST /api/messaging/conversations` | `participantSub` ; crée une conversation avec l'appelant | 201, 400, 409 |
| `GET /api/messaging/conversations?page=&size=` | Conversations de l'appelant, paginées | 200, 400 |
| `GET /api/messaging/conversations/{id}` | Uniquement les participants | 200, 403, 404 |
| `POST /api/messaging/conversations/{id}/messages` | `content`, expéditeur issu du JWT | 201, 400, 403, 404 |
| `GET /api/messaging/conversations/{id}/messages?page=&size=` | Messages paginés, plus récents d'abord | 200, 403, 404 |
| `PUT /api/messaging/conversations/{id}/read` | Marque comme lus les messages de l'autre participant | 200, 403, 404 |

Le Gateway route `/api/messaging/**` vers Messagerie et ne publie pas de route interne. La messagerie publie `MessageSent` via RabbitMQ, selon `rabbitmq-messaging.md`.

## Appels REST synchrones et modes dégradés prévus

**Pourquoi synchrone ?** L'appelant a besoin de la donnée pour terminer l'écran ou le traitement en cours. Les vérifications d'habilitation et de consentement actuellement câblées utilisent des appels REST avec délai. Les autres appels, circuit breakers et replis du tableau ci-dessous restent une cible de conception.

| Appelant → cible | Donnée échangée | Repli si la cible est indisponible |
|---|---|---|
| Consultation → Dossier médical | Historique autorisé, à l'ouverture de la consultation | Consultation ouverte avec le bandeau « Historique indisponible » |
| Consultation → AI Service | Résumé clinique si la réponse arrive dans le délai | Le praticien lit les symptômes bruts et notes |
| Urgences → Ressources | Structures proches et coordonnées | `StructureSnapshot` local affiché avec sa date |
| Urgences → Dossier médical | Groupe sanguin pour l'appariement | Alerte créée avec groupe inconnu, contrôle sur place |
| AI Service → Dossier médical | Contexte minimal pour le RAG | Analyse non contextualisée (`contextualise = false`) |
| Notification → Accréditation | Langue et coordonnées | `CoordonneesCache` ou e-mail du JWT, sinon reprise puis `ECHEC_FINAL` |
