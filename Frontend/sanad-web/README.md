# Frontend Angular — Sanad AI

PWA Angular 21 pour les patients, praticiens, organisations et coordinateurs. L'application utilise Keycloak (realm `sanad`) et transmet le jeton au Gateway pour les routes `/api/**`.

```powershell
npm install
npm start
```

Ouvrir `http://localhost:4200/`. Le proxy de développement dans `proxy.conf.json` envoie les appels API vers `http://127.0.0.1:8080`. Démarrer d'abord la pile décrite dans le [README principal](../../README.md). Les utilisateurs de démonstration peuvent être créés par `python scripts/e2e_smoke.py` depuis la racine, puis se connecter avec le mot de passe local `sanad-test-only-123`. Ne pas utiliser ces identifiants dans un environnement partagé.

```powershell
npm run build
```

La compilation génère le service worker et le manifeste PWA dans `dist/sanad-web/browser/`. L'interface donne accès aux principaux formulaires des microservices. Le parcours automatisé de bout en bout vérifie les API.
Un contrôle navigateur ciblé est disponible avec `node browser-smoke.mjs` après le lancement de la pile et la création des comptes de démonstration par `scripts/e2e_smoke.py`. Il utilise Chrome installé localement, teste la connexion Keycloak des rôles patient, praticien, administrateur, organisation et coordinateur, les écrans Consultation/Accréditation et leur mise en page mobile. Il écrit des captures dans `output/runtime/browser-smoke.png` et `output/runtime/browser-smoke-mobile.png`. Les autres écrans nécessitent encore une revue visuelle détaillée.
