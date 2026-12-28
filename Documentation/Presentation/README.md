# Présentation — Validation 1

Support projetable : [Sanad-AI-Validation1.pdf](Sanad-AI-Validation1.pdf). La [trame orale](Validation1-support.md) répartit les dix minutes et prépare les questions individuelles. Pour régénérer le PDF : `python scripts/build_validation1_support.py` depuis la racine du dépôt.

Plan proposé (10 minutes, chaque membre présente au moins son microservice) :

1. Sujet, problème et acteurs — cas d'utilisation global (`../Diagrams/uml/01-cas-utilisation-global.png`)
2. Découpage en microservices et propriété des données
3. Architecture technique — Gateway, Eureka, Config Server, Keycloak, RabbitMQ, Docker (`../Diagrams/architecture.md`)
4. Un microservice par membre : responsabilités, classes, base et justification, API REST, interactions et mode dégradé
5. Démonstration du dépôt : structure, projets créés, historique Git, tableau GitHub Projects
