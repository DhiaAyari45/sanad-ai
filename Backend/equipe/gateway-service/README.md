# Gateway — travail de groupe

Point d'entrée HTTP sur le port 8080. Il valide les JWT Keycloak, route les chemins `/api/**` vers les services et ne publie aucun chemin `/internal/**`.

Depuis ce dossier : `./mvnw spring-boot:run` (Windows : `.\mvnw.cmd spring-boot:run`). Les URL des services sont configurables avec les variables `*_URL` de `application.yml`.
