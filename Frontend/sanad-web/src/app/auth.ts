import { Injectable, signal } from '@angular/core';
import Keycloak from 'keycloak-js';
import { environment } from '../environments/environment';

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly client = new Keycloak(environment.keycloak);
  readonly ready = signal(false);
  readonly authenticated = signal(false);
  readonly user = signal('');
  readonly subject = signal('');
  readonly roles = signal<string[]>([]);
  private readonly initialized: Promise<void>;

  constructor() {
    this.initialized = this.client.init({ onLoad: 'check-sso', checkLoginIframe: false, pkceMethod: 'S256' })
      .then(ok => {
        this.authenticated.set(ok);
        this.user.set(this.client.tokenParsed?.['preferred_username'] as string || '');
        this.subject.set(this.client.tokenParsed?.sub || '');
        const realm = this.client.tokenParsed?.['realm_access'] as { roles?: string[] } | undefined;
        this.roles.set(realm?.roles || []);
      })
      .catch(() => undefined)
      .finally(() => this.ready.set(true));
  }
  /** Résout lorsque la session Keycloak a été vérifiée (utilisé par les guards). */
  whenReady(): Promise<void> { return this.initialized; }
  login(redirectUri: string = location.origin): void { void this.client.login({ redirectUri }); }
  logout(): void { void this.client.logout({ redirectUri: location.origin }); }
  async token(): Promise<string> {
    if (!this.client.authenticated) return '';
    try {
      await this.client.updateToken(30);
    } catch {
      // Session expirée : on renvoie vers la page de connexion plutôt que d'envoyer un jeton périmé.
      this.login(location.href);
      return '';
    }
    return this.client.token || '';
  }
  hasRole(role: string): boolean { return this.roles().includes(role); }
  hasAnyRole(roles: readonly string[]): boolean { return roles.some(role => this.hasRole(role)); }
}
