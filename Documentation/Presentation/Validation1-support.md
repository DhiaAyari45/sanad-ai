# Sanad AI — support de soutenance, validation 1

Durée cible : 10 minutes. Chaque responsable présente son propre microservice. Ce document sert de trame orale et de liste des visuels à afficher ; l'équipe peut le convertir en diapositives avant la séance.

## 1. Problème et acteurs — 1 minute

En zone de crise, les disponibilités médicales changent vite et les acteurs ne disposent pas d'une information commune fiable. Sanad AI coordonne patients, praticiens, structures de santé, ONG, donateurs, coordinateurs terrain et administrateurs. Les cas d'utilisation sont illustrés dans `../Diagrams/uml/01-cas-utilisation-global.png`.

**Périmètre de la validation :** montrer la conception et les projets créés. Les fonctions métier seront réalisées après validation, conformément à la grille.

## 2. Découpage et données — 1 minute

Afficher `../Diagrams/architecture.md`. Chaque contexte possède une capacité métier et ses données : Accréditation décide des habilitations, Consultation gère rendez-vous et sessions, Dossier médical conserve les informations cliniques, Ressources gère les stocks, Urgences coordonne le terrain, AI produit une aide à l'analyse, Notification suit les envois et Messagerie gère les conversations privées. Une base par service évite de coupler les schémas et les déploiements.

## 3. Présentations individuelles — 6 minutes

Chaque personne dispose d'environ une minute. Montrer son diagramme de classes et trois routes représentatives du contrat `../Contracts/rest-api.md`. Répondre toujours à quatre questions : responsabilité, données détenues, interactions, repli en cas de panne.

| Responsable | Service | Modèle à afficher | Exemple d'interaction et de repli |
|---|---|---|---|
| Mohamed Amine Jery | Accréditation | `../Diagrams/uml/04-classes-accreditation.png` | Publie `ProfessionalVerified` ; Notification réessaie si les coordonnées ne sont pas disponibles |
| Rayen Haddad | Consultation | `../Diagrams/uml/06-classes-consultation.png` | Lit l'historique via REST ; ouvre la session sans historique si Dossier médical ne répond pas |
| Chahine Tabbabi | Dossier médical | `../Diagrams/uml/08-classes-dossier-medical.png` | Reçoit les prescriptions par RabbitMQ ; contrôle le consentement avant de fournir un contexte IA |
| Dhia Ayari | Ressources | `../Diagrams/uml/10-classes-ressources.png` | Fournit les structures proches à Urgences ; Urgences utilise son dernier instantané en cas de panne |
| Firas Khatib | Urgences | `../Diagrams/uml/12-classes-urgences.png` | Publie `ResourceRequested` ; garde l'alerte même si Ressources est indisponible |
| Aziz Rajhi | AI Service et Messagerie | `../Diagrams/uml/14-classes-ai-service.png` | AI utilise un contexte minimal consenti, sinon une analyse non contextualisée ; Messagerie publie `MessageSent` sans contenu privé |

Notification est un contexte transversal dont le responsable doit encore être désigné. Si un septième membre en est responsable, lui réserver sa minute et raccourcir l'introduction.

## 4. Architecture et choix de communication — 1 minute

Afficher `../Diagrams/architecture.md`. Angular appelle le Gateway ; Keycloak délivre les JWT ; Eureka découvre les services ; Config Server centralise la configuration ; Docker compose l'environnement. REST/OpenFeign est choisi quand une donnée est nécessaire immédiatement à la réponse. RabbitMQ est choisi pour les faits métier qui peuvent être traités ensuite par plusieurs consommateurs. Les événements ont un `eventId` pour la déduplication. Les bases restent privées.

## 5. Démonstration du dépôt — 1 minute

Montrer `Backend/`, `Frontend/`, `Documentation/Presentation/`, `Documentation/Diagrams/` et le README racine. Ouvrir un `pom.xml`, lancer une route `/status`, montrer le diagramme, le tableau GitHub Projects et l'historique de commits. Vérifier avant la séance que le dépôt public est accessible sans connexion.

## Questions probables (partie individuelle)

- **Contexte borné :** frontière d'une responsabilité métier, avec ses règles et ses données ; les autres services passent par une API ou un événement.
- **Pourquoi une base par service ?** Pour garder la propriété des données et permettre une évolution indépendante des schémas. Une jointure SQL entre services est exclue.
- **Gateway et Eureka ?** Le Gateway est l'entrée du client et route les requêtes ; Eureka permet de trouver les instances des services Java.
- **Synchrone ou asynchrone ?** Synchrone pour une réponse attendue immédiatement, avec délai et repli. Asynchrone pour notifier un fait sans bloquer l'opération d'origine.
- **Si un service est en panne ?** Garder l'opération sûre, utiliser un instantané daté ou afficher l'information indisponible ; rejouer les événements non traités.
- **Pourquoi PostgreSQL ou MongoDB ?** PostgreSQL pour les relations et transactions de stock, rendez-vous et habilitations ; MongoDB pour les dossiers ou alertes à structure évolutive et géolocalisation.
- **Pourquoi FastAPI pour AI ?** L'écosystème Python facilite l'intégration des traitements IA ; le service reste isolé derrière une API et ne lit pas les bases des autres.

## Vérifications avant la séance

- Chaque responsable relit son propre modèle, ses routes, ses événements et son comportement de repli.
- Chaque responsable crée de vrais commits personnels depuis son compte ; ne pas attribuer à tort un commit d'un autre membre.
- Déposer le lien GitHub, le nom Sanad AI et la liste des membres sur Blackboard.
- Répéter une fois au chronomètre et vérifier la lisibilité des diagrammes projetés.
