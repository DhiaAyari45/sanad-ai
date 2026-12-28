import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { AuthService } from './auth';

/**
 * Exige une session Keycloak et, si la route déclare `data.roles`, au moins un de ces rôles.
 * Ce contrôle améliore l'ergonomie ; l'autorisation réelle reste appliquée par chaque microservice.
 */
export const authGuard: CanActivateFn = async (route, state) => {
  const auth = inject(AuthService);
  const router = inject(Router);
  await auth.whenReady();
  if (!auth.authenticated()) {
    auth.login(location.origin + state.url);
    return false;
  }
  const roles = route.data['roles'] as string[] | undefined;
  if (roles && !auth.hasAnyRole(roles)) return router.createUrlTree(['/acces-refuse']);
  return true;
};
