"""Create the missing, intentionally thin Validation 1 service projects.

The assessment expects projects that start, while business logic comes after
the design review. Re-running this script does not overwrite existing files.
"""

from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[1]
SERVICES = [
    ("mohamed-amine-jery", "accreditation-service", "accreditation", 8081, "Accréditation et Habilitation"),
    ("rayen-haddad", "consultation-service", "consultation", 8082, "Consultation"),
    ("chahine-tabbabi", "medical-record-service", "records", 8083, "Dossier médical"),
    ("firas-khatib", "emergency-service", "emergencies", 8085, "Urgences et Coordination terrain"),
    ("equipe/notification-service", "notification-service", "notifications", 8086, "Notification"),
]


def write_new(path: Path, contents: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_text(contents, encoding="utf-8", newline="\n")
        print(path.relative_to(ROOT))


for owner, name, context, port, title in SERVICES:
    base = ROOT / "Backend" / owner / name if owner != name else ROOT / "Backend" / name
    docs = "../../../" if owner != name else "../../"
    package = context.replace("-", "")
    java = base / "src" / "main" / "java" / "tn" / "esprit" / "sanad" / package
    class_name = "".join(part.title() for part in name.split("-")) + "Application"
    write_new(base / "pom.xml", f"""<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
         xsi:schemaLocation="http://maven.apache.org/POM/4.0.0 https://maven.apache.org/xsd/maven-4.0.0.xsd">
    <modelVersion>4.0.0</modelVersion>
    <parent>
        <groupId>org.springframework.boot</groupId>
        <artifactId>spring-boot-starter-parent</artifactId>
        <version>4.1.2</version>
        <relativePath/>
    </parent>
    <groupId>tn.esprit.sanad</groupId>
    <artifactId>{name}</artifactId>
    <version>0.0.1-SNAPSHOT</version>
    <properties><java.version>17</java.version></properties>
    <dependencies>
        <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-webmvc</artifactId></dependency>
        <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-actuator</artifactId></dependency>
        <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-test</artifactId><scope>test</scope></dependency>
    </dependencies>
    <build><plugins><plugin><groupId>org.springframework.boot</groupId><artifactId>spring-boot-maven-plugin</artifactId></plugin></plugins></build>
</project>
""")
    write_new(java / f"{class_name}.java", f"""package tn.esprit.sanad.{package};

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication
public class {class_name} {{
    public static void main(String[] args) {{
        SpringApplication.run({class_name}.class, args);
    }}
}}
""")
    write_new(java / "StatusController.java", f"""package tn.esprit.sanad.{package};

import java.time.Instant;
import java.util.Map;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class StatusController {{
    @GetMapping("/api/{context}/status")
    public Map<String, String> status() {{
        return Map.of("service", "{name}", "status", "UP", "timestamp", Instant.now().toString());
    }}
}}
""")
    write_new(base / "src" / "main" / "resources" / "application.yml", f"""server:
  port: ${{PORT:{port}}}
spring:
  application:
    name: {name}
management:
  endpoints:
    web:
      exposure:
        include: health,info
""")
    write_new(base / "README.md", f"""# {title} — {name}

Projet Spring Boot 4, Java 17, créé pour la validation 1. Il démarre sans infrastructure externe et expose `GET /api/{context}/status` sur le port {port}.

La conception détaillée (responsabilités, modèle de données, API REST et interactions) figure dans `{docs}Documentation/Contracts/rest-api.md` et `{docs}Documentation/Diagrams/`. Le code métier et les intégrations seront ajoutés après validation de la conception.

Depuis ce dossier : `.\\mvnw.cmd spring-boot:run` sous Windows, ou `./mvnw spring-boot:run` sous Linux/macOS.
""")
    template = ROOT / "Backend" / "dhia-ayari" / "resources-service"
    for relative in ("mvnw", "mvnw.cmd", ".mvn/wrapper/maven-wrapper.properties"):
        target = base / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            shutil.copy2(template / relative, target)
            print(target.relative_to(ROOT))

ai = ROOT / "Backend" / "aziz-rajhi" / "ai-service"
write_new(ai / "requirements.txt", "fastapi>=0.115,<1\nuvicorn>=0.30,<1\n")
write_new(ai / "app" / "__init__.py", "")
write_new(ai / "app" / "main.py", """from datetime import datetime, timezone

from fastapi import FastAPI

app = FastAPI(title="Sanad AI — AI Service", version="0.1.0")


@app.get("/api/ai/status")
def status() -> dict[str, str]:
    return {
        "service": "ai-service",
        "status": "UP",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
""")
write_new(ai / "README.md", """# AI Service

Projet FastAPI créé pour la validation 1. La conception prévoit le triage assisté, les résumés cliniques et la prévision des ruptures, avec PostgreSQL et Qdrant privés au service. Aucun avis médical automatisé n'est encore produit.

Depuis ce dossier : `python -m pip install -r requirements.txt`, puis `python -m uvicorn app.main:app --port 8000`. Vérifier `GET http://localhost:8000/api/ai/status`.

API prévue : `../../../Documentation/Contracts/rest-api.md`. Interactions et architecture : `../../../Documentation/Diagrams/architecture.md`.
""")
write_new(ROOT / "Frontend" / "README.md", """# Frontend Sanad AI

Emplacement réservé au client Angular PWA prévu par l'architecture. Le développement du client commencera après validation de la conception microservices.
""")
