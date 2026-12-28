package tn.esprit.sanad.config;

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

/** Démarre le Config Server (profil native) et vérifie qu'il sert la configuration partagée. */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
class ConfigServerTest {
    @Autowired Environment env;

    private HttpResponse<String> get(String path) throws Exception {
        String port = env.getProperty("local.server.port");
        return HttpClient.newHttpClient().send(
            HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + port + path)).GET().build(),
            HttpResponse.BodyHandlers.ofString());
    }

    @Test
    void leConfigServerSertLaConfigurationDUnMicroservice() throws Exception {
        HttpResponse<String> r = get("/resources-service/default");
        assertEquals(200, r.statusCode());
        assertTrue(r.body().contains("\"name\":\"resources-service\""));
        assertTrue(r.body().contains("classpath:/config/application.yml"), r.body());
    }

    @Test
    void laSanteEstExposee() throws Exception {
        assertEquals(200, get("/actuator/health").statusCode());
    }
}
