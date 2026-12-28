package tn.esprit.sanad.gateway;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.List;
import org.junit.jupiter.api.Test;
import org.springframework.security.oauth2.core.OAuth2TokenValidator;
import org.springframework.security.oauth2.core.OAuth2TokenValidatorResult;
import org.springframework.security.oauth2.jwt.Jwt;

/** Le Gateway n'accepte que les jetons Keycloak destinés à l'API Sanad (audience sanad-api). */
class JwtAudienceValidatorTest {
    private final OAuth2TokenValidator<Jwt> validator = JwtAudienceConfig.audienceValidator("sanad-api");

    private static Jwt jwt(List<String> audience) {
        Jwt.Builder b = Jwt.withTokenValue("t").header("alg", "none").subject("u1");
        if (audience != null) b.audience(audience);
        return b.build();
    }

    @Test
    void jetonPourSanadApiAccepte() {
        assertFalse(validator.validate(jwt(List.of("account", "sanad-api"))).hasErrors());
    }

    @Test
    void jetonPourUnAutreClientRefuse() {
        OAuth2TokenValidatorResult r = validator.validate(jwt(List.of("account")));
        assertTrue(r.hasErrors());
        assertEquals("invalid_token", r.getErrors().iterator().next().getErrorCode());
    }

    @Test
    void jetonSansAudienceRefuse() {
        assertTrue(validator.validate(jwt(null)).hasErrors());
    }
}
