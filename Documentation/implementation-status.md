# État d'implémentation — Sanad AI

Dernière vérification locale : `python scripts/e2e_smoke.py`, `node Frontend/sanad-web/browser-smoke.mjs` et `npm run build` passent. Les tests utilisent des comptes et données synthétiques. Ils couvrent le Gateway, Keycloak, Accréditation (dont PDF et OCR), Consultation, Dossier médical, Ressources, Urgences, Messagerie, Notification, AI Service et les vues Angular principales.

| Responsable | Parcours livrés et vérifiés | Travail restant avant de déclarer toute la conception terminée |
|---|---|---|
| Mohamed Amine Jery | Dossiers, liste administrateur, justificatifs chiffrés dans MinIO, téléchargement autorisé, analyse à la demande du texte/PDF/image avec OCR, décisions, habilitations, consentements | Analyse documentaire automatique sur événement et événements d'habilitation/consentement |
| Rayen Haddad | Créneaux, réservation, session, chat, prescription et événement `PrescriptionIssued`, historique avec consentement, notification de rendez-vous | Intégration vidéo contrôlée et résumé clinique automatisé |
| Chahine Tabbabi | Dossier patient, contrôle du consentement, historique filtré, journal d'accès, projection des ordonnances reçues par RabbitMQ et lecture consentie | Pièces médicales dans MinIO |
| Dhia Ayari | Structures, médicaments, stock versionné, recherche de disponibilité avec cache Redis et invalidation après mise à jour, campagnes, dons, événements `StockUpdated`, `StockCritical`, `CampaignLaunched` et `DonationReceived` avec outbox | Liaison automatique entre besoins et campagnes |
| Firas Khatib | Alertes, besoins, interventions, donneurs proches, notification au patient | Lien automatique entre besoins et campagnes, disponibilité des structures, diffusion ciblée aux donneurs |
| Aziz Rajhi | Messagerie avec outbox ; triage en revue clinique et tendance de stock alimentée par RabbitMQ | Modèle IA à configurer, résumés contextualisés et recherche Qdrant |
| Équipe | Gateway, Eureka, Config Server, Keycloak, Notification pour messages, rendez-vous, alertes, stocks critiques et dons, frontend Angular PWA ; contrôle navigateur des rôles patient, praticien, administrateur, organisation et coordinateur, avec captures ordinateur/mobile | Livraison e-mail, tests navigateur détaillés des autres écrans, déploiement partagé et supervision d'exploitation |

Les flux RabbitMQ opérationnels et les flux prévus sont distingués dans [le contrat d'événements](Contracts/rabbitmq-events.md). Aucun résultat du service IA ne constitue un diagnostic ou une prescription. Le projet ne doit pas être présenté comme totalement terminé tant que la colonne « Travail restant » n'est pas traitée et vérifiée.
