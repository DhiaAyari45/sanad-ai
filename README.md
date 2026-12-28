# Sanad AI

Application locale de coordination sanitaire en microservices, réalisée pour le mini-projet AWD (ESPRIT 2026–2027). Le frontend est une PWA Angular. Les API passent par Spring Cloud Gateway et utilisent les jetons du realm Keycloak `sanad`.

## Répartition du travail

| Responsable | Dossier | Fonction |
|---|---|---|
| Mohamed Amine Jery | `Backend/mohamed-amine-jery/accreditation-service/` | Vérification, justificatifs, habilitations et consentements |
| Rayen Haddad | `Backend/rayen-haddad/consultation-service/` | Créneaux, rendez-vous et consultations |
| Chahine Tabbabi | `Backend/chahine-tabbabi/medical-record-service/` | Dossiers médicaux et accès consentis |
| Dhia Ayari | `Backend/dhia-ayari/resources-service/` | Structures, médicaments, stocks, campagnes et dons |
| Firas Khatib | `Backend/firas-khatib/emergency-service/` | Alertes, besoins et interventions |
| Aziz Rajhi | `Backend/aziz-rajhi/ai-service/` et `Backend/aziz-rajhi/messaging-service/` | Aide au triage, tendance de stock et messagerie |
| Équipe | `Backend/equipe/notification-service/`, `gateway-service/`, `config-service/`, `discovery-service/` | Notifications et infrastructure applicative |
| Équipe | `Frontend/sanad-web/` | Interface Angular |

Les fichiers sont rangés par personne ou par travail de groupe. Cette organisation ne constitue pas une preuve de contribution Git personnelle ; chaque membre doit vérifier et committer son propre travail.

## Démarrage local

Prérequis : Docker Desktop, Java 17, Python 3, Node.js compatible Angular 21 et PowerShell. Tesseract est nécessaire pour l'OCR des images et PDF scannés. Depuis la racine du dépôt :

```powershell
.\scripts\start-local.ps1
```

Le script démarre Docker Compose, les dix services Java, AI Service et Angular ; il réutilise les processus déjà actifs. Les sorties sont dans `output/runtime/`. L'option `-Rebuild` recompile les services Java arrêtés. Si la politique PowerShell bloque le script, utiliser `powershell -ExecutionPolicy Bypass -File scripts/start-local.ps1`.

Pour un démarrage manuel, lancer les services dans des terminaux séparés avec `.\mvnw.cmd spring-boot:run` depuis leurs dossiers. Démarrer `config-service` et `discovery-service`, puis les huit services Java : `gateway-service`, `accreditation-service`, `consultation-service`, `medical-record-service`, `resources-service`, `emergency-service`, `notification-service`, `messaging-service`. Depuis `Backend/aziz-rajhi/ai-service` :

```powershell
python -m pip install -r requirements.txt
python run.py
```

Depuis `Frontend/sanad-web` :

```powershell
npm install
npm start
```

Ouvrir `http://localhost:4200/`. Le Gateway est sur `http://localhost:8080/`, Keycloak sur `http://localhost:8180/`. Le client Angular utilise Keycloak et un proxy de développement pour `/api`. Voir [l'infrastructure](Backend/Infrastructure/README.md) et [le frontend](Frontend/sanad-web/README.md) pour les ports et paramètres.

## Vérification

Avec toute la pile démarrée, installer `scripts/requirements-e2e.txt` puis lancer `python scripts/e2e_smoke.py`. Ce test crée des comptes et données synthétiques locaux, puis vérifie l'accréditation (dont l'OCR image et PDF), les ressources, la consultation, le dossier, les urgences, la messagerie, les notifications et le flux stock → RabbitMQ → IA. Le test utilise un client Keycloak à mot de passe réservé au développement local. `npm run build` vérifie le frontend.

## État et limites

Le parcours local ci-dessus est opérationnel. Les écrans Angular couvrent les principales actions de chaque rôle. Le triage peut préparer une revue clinique ; sans modèle externe configuré, il termine avec `REVIEW_REQUIRED`. La prévision de rupture utilise deux observations de stock et indique une confiance faible. Le résumé IA exige `AI_MODEL_URL` et `AI_MODEL_NAME`. Les événements et fonctions supplémentaires encore prévus sont distingués des fonctions livrées dans les [contrats RabbitMQ](Documentation/Contracts/rabbitmq-events.md). Aucun avis médical automatisé ne doit être utilisé comme diagnostic.

Documentation : [état d'implémentation](Documentation/implementation-status.md), [architecture](Documentation/Diagrams/architecture.md), [API REST](Documentation/Contracts/rest-api.md), [présentation](Documentation/Presentation/README.md).
