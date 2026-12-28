# syntax=docker/dockerfile:1
FROM eclipse-temurin:17-jdk AS build
WORKDIR /workspace
COPY .mvn .mvn
COPY mvnw pom.xml ./
COPY src src
# Le cache Maven est partagé entre les services : les dépendances ne sont téléchargées qu'une fois.
RUN --mount=type=cache,id=sanad-m2,target=/root/.m2,sharing=locked \
    chmod +x mvnw && ./mvnw -B -q package -DskipTests

FROM eclipse-temurin:17-jre
WORKDIR /app
COPY --from=build /workspace/target/*.jar app.jar
USER 10001
ENTRYPOINT ["java", "-jar", "/app/app.jar"]
