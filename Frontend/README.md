# Frontend Sanad AI

Le client Angular se trouve dans `sanad-web/`. Il utilise Keycloak pour la connexion et appelle les microservices via le Gateway (port 8080).

```powershell
cd Frontend/sanad-web
npm.cmd install
npm.cmd start
```

Ouvrir `http://localhost:4200`. Démarrer Keycloak, le Gateway et les services nécessaires avant d'utiliser les écrans métier.
