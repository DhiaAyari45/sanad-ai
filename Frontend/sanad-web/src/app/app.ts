import { Component, inject, signal } from '@angular/core';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { AuthService } from './auth';
import { Icon } from './shared/icon';

interface NavEntry { path: string; label: string; icon: string; roles?: string[] }

@Component({
  selector: 'app-root',
  imports: [RouterOutlet, RouterLink, RouterLinkActive, Icon],
  templateUrl: './app.html',
})
export class App {
  readonly auth = inject(AuthService);
  readonly menuOpen = signal(false);
  readonly nav: NavEntry[] = [
    { path: '/', label: 'Accueil', icon: 'home' },
    { path: '/ressources', label: 'Ressources', icon: 'box' },
    { path: '/consultations', label: 'Consultations', icon: 'calendar' },
    { path: '/urgences', label: 'Urgences', icon: 'alert' },
    { path: '/messagerie', label: 'Messagerie', icon: 'message' },
    { path: '/dossiers', label: 'Dossiers médicaux', icon: 'file' },
    { path: '/accreditation', label: 'Accréditation', icon: 'shield', roles: ['praticien', 'organisation', 'admin'] },
    { path: '/notifications', label: 'Notifications', icon: 'bell' },
    { path: '/ia', label: 'Assistance IA', icon: 'spark' },
  ];
  /** Raccourcis affichés en bas de l'écran sur téléphone. */
  readonly tabs: NavEntry[] = [
    { path: '/', label: 'Accueil', icon: 'home' },
    { path: '/consultations', label: 'Consultations', icon: 'calendar' },
    { path: '/messagerie', label: 'Messages', icon: 'message' },
    { path: '/dossiers', label: 'Dossiers', icon: 'file' },
  ];
  visible(entry: NavEntry): boolean {
    return !entry.roles || !this.auth.authenticated() || this.auth.hasAnyRole(entry.roles);
  }
}
