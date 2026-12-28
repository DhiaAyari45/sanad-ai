// Développement (port 4200) : Keycloak local. Déploiement : Keycloak est sur la même adresse, sous /auth.
const keycloakUrl = location.port === '4200' ? 'http://localhost:8180' : `${location.origin}/auth`;

export const environment = {
  keycloak: {
    url: keycloakUrl,
    realm: 'sanad',
    clientId: 'sanad-web',
  },
};
