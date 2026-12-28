import { Routes } from '@angular/router';
import { authGuard } from './guards';
import { ForbiddenPage, HomePage } from './features/home';

/**
 * Une route par domaine, chargée à la demande. `data.roles` limite l'accès côté interface ;
 * les microservices appliquent de leur côté les mêmes règles sur le jeton.
 */
export const routes: Routes = [
  { path: '', component: HomePage, title: 'Sanad AI' },
  { path: 'ressources', canActivate: [authGuard], title: 'Ressources — Sanad AI',
    loadComponent: () => import('./features/resources').then(m => m.ResourcesPage) },
  { path: 'consultations', canActivate: [authGuard], title: 'Consultations — Sanad AI',
    loadComponent: () => import('./features/consultations').then(m => m.ConsultationsPage) },
  { path: 'urgences', canActivate: [authGuard], title: 'Urgences — Sanad AI',
    loadComponent: () => import('./features/emergencies').then(m => m.EmergenciesPage) },
  { path: 'messagerie', canActivate: [authGuard], title: 'Messagerie — Sanad AI',
    loadComponent: () => import('./features/messaging').then(m => m.MessagingPage) },
  { path: 'dossiers', canActivate: [authGuard], title: 'Dossiers médicaux — Sanad AI',
    loadComponent: () => import('./features/records').then(m => m.RecordsPage) },
  { path: 'accreditation', canActivate: [authGuard], data: { roles: ['praticien', 'organisation', 'admin'] },
    title: 'Accréditation — Sanad AI', loadComponent: () => import('./features/accreditation').then(m => m.AccreditationPage) },
  { path: 'notifications', canActivate: [authGuard], title: 'Notifications — Sanad AI',
    loadComponent: () => import('./features/notifications').then(m => m.NotificationsPage) },
  { path: 'ia', canActivate: [authGuard], title: 'Assistance IA — Sanad AI',
    loadComponent: () => import('./features/assistant').then(m => m.AssistantPage) },
  { path: 'acces-refuse', component: ForbiddenPage, title: 'Accès refusé — Sanad AI' },
  { path: '**', redirectTo: '' },
];
