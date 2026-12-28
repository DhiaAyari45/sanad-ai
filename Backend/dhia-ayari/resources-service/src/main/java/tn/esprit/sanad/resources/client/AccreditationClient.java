package tn.esprit.sanad.resources.client;

import org.springframework.cloud.openfeign.FeignClient;
import org.springframework.http.HttpHeaders;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestHeader;

/**
 * Appel synchrone vers Accréditation & Habilitation, résolu par Eureka (nom logique du service).
 * Le jeton de l'utilisateur est relayé : Accréditation vérifie l'habilitation de l'appelant.
 */
@FeignClient(name = "accreditation-service", contextId = "resourcesAccreditationClient")
public interface AccreditationClient {

    /** 200 si l'appelant a une habilitation active, 404 sinon. */
    @GetMapping("/api/accreditation/habilitations/me")
    void myHabilitation(@RequestHeader(HttpHeaders.AUTHORIZATION) String authorization);
}
