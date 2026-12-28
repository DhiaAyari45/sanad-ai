package tn.esprit.sanad.discovery;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.core.env.Environment;

/** Démarre le serveur Eureka et vérifie qu'un service peut s'y enregistrer puis être découvert. */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
class EurekaServerTest {
    @Autowired Environment env;
    private final HttpClient http = HttpClient.newHttpClient();

    private String base() { return "http://127.0.0.1:" + env.getProperty("local.server.port") + "/eureka/apps"; }

    @Test
    void leRegistreEstAccessible() throws Exception {
        HttpResponse<String> r = http.send(HttpRequest.newBuilder(URI.create(base()))
            .header("Accept", "application/json").GET().build(), HttpResponse.BodyHandlers.ofString());
        assertEquals(200, r.statusCode());
        assertTrue(r.body().contains("applications"));
    }

    @Test
    void unServiceSEnregistreEtEstDecouvertParSonNom() throws Exception {
        String instance = """
            {"instance":{"instanceId":"test:resources-service:8084","hostName":"127.0.0.1","app":"RESOURCES-SERVICE",
             "ipAddr":"127.0.0.1","status":"UP","port":{"$":8084,"@enabled":"true"},
             "dataCenterInfo":{"@class":"com.netflix.appinfo.InstanceInfo$DefaultDataCenterInfo","name":"MyOwn"}}}""";
        HttpResponse<String> register = http.send(HttpRequest.newBuilder(URI.create(base() + "/RESOURCES-SERVICE"))
            .header("Content-Type", "application/json").POST(HttpRequest.BodyPublishers.ofString(instance)).build(),
            HttpResponse.BodyHandlers.ofString());
        assertEquals(204, register.statusCode());

        HttpResponse<String> found = http.send(HttpRequest.newBuilder(URI.create(base() + "/RESOURCES-SERVICE"))
            .header("Accept", "application/json").GET().build(), HttpResponse.BodyHandlers.ofString());
        assertEquals(200, found.statusCode());
        assertTrue(found.body().contains("\"ipAddr\":\"127.0.0.1\""), found.body());
    }
}
