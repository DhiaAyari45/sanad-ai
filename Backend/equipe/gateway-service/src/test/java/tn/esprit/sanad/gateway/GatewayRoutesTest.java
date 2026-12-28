package tn.esprit.sanad.gateway;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.InputStream;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Test;
import org.yaml.snakeyaml.Yaml;

/** Les routes du Gateway passent par Eureka (lb://) et couvrent chaque microservice. */
class GatewayRoutesTest {
    private static Map<String, String> uriById;

    @BeforeAll
    @SuppressWarnings("unchecked")
    static void load() throws Exception {
        try (InputStream in = GatewayRoutesTest.class.getResourceAsStream("/application.yml")) {
            Map<String, Object> yaml = new Yaml().load(in);
            Object routes = path(yaml, "spring", "cloud", "gateway", "server", "webflux", "routes");
            uriById = ((List<Map<String, Object>>) routes).stream()
                .collect(Collectors.toMap(r -> (String) r.get("id"), r -> (String) r.get("uri")));
        }
    }

    @SuppressWarnings("unchecked")
    private static Object path(Map<String, Object> node, String... keys) {
        Object current = node;
        for (String k : keys) current = ((Map<String, Object>) current).get(k);
        return current;
    }

    @Test
    void chaqueServiceMetierEstRouteParEureka() {
        Map<String, String> expected = Map.of(
            "accreditation", "lb://accreditation-service",
            "consultation", "lb://consultation-service",
            "records", "lb://medical-record-service",
            "resources", "lb://resources-service",
            "emergencies", "lb://emergency-service",
            "notifications", "lb://notification-service",
            "messaging", "lb://messaging-service");
        expected.forEach((id, uri) -> assertEquals(uri, uriById.get(id), "route " + id));
    }

    @Test
    void aucuneRouteJavaNePointeVersUneAdresseFixe() {
        uriById.forEach((id, uri) -> {
            if (!id.equals("ai")) assertTrue(uri.startsWith("lb://"), id + " -> " + uri);
        });
    }

    @Test
    void leServiceIaPythonGardeUneUrlConfigurable() {
        assertTrue(uriById.get("ai").contains("AI_URL"));
    }
}
