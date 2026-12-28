import { Component, computed, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { Feature, Item } from '../shared/feature';
import { newestFirst } from '../shared/format';
import { Icon } from '../shared/icon';

@Component({
  selector: 'app-home',
  imports: [RouterLink, Icon],
  templateUrl: './home.html',
})
export class HomePage extends Feature {
  readonly alerts = signal<Item[]>([]);
  readonly stocks = signal<Item[]>([]);
  readonly campaigns = signal<Item[]>([]);
  readonly notifications = signal<Item[]>([]);
  readonly appointments = signal<Item[]>([]);
  readonly managesStock = this.auth.hasAnyRole(['organisation', 'admin']);
  readonly managesAlerts = this.auth.hasAnyRole(['coordinateur', 'admin']);
  readonly consults = this.auth.hasAnyRole(['patient', 'praticien']);
  readonly todo = computed(() => this.alerts().length + this.stocks().length);
  readonly heading = computed(() => {
    if (!this.loaded() || this.error() || !(this.managesStock || this.managesAlerts)) return `Bonjour ${this.auth.user()}`;
    if (!this.todo()) return 'Rien d’urgent pour le moment';
    return this.todo() === 1 ? '1 point à traiter' : `${this.todo()} points à traiter`;
  });

  async refresh(): Promise<void> {
    if (!this.auth.authenticated()) return;
    const list = (enabled: boolean, url: string): Promise<Item[]> => enabled ? this.api.get<Item[]>(url) : Promise.resolve([]);
    const [alerts, stocks, campaigns, notifications, appointments] = await Promise.allSettled([
      list(this.managesAlerts, '/api/emergencies/alerts'),
      list(this.managesStock, '/api/resources/medicines?q=&zone='),
      list(this.managesStock, '/api/resources/campaigns'),
      list(true, '/api/notifications/me'),
      list(this.consults, '/api/consultations/appointments'),
    ]);
    const value = (result: PromiseSettledResult<Item[]>): Item[] => result.status === 'fulfilled' ? result.value : [];
    this.alerts.set(value(alerts).filter(a => a['status'] === 'OPEN' || a['status'] === 'IN_PROGRESS'));
    this.stocks.set(value(stocks).filter(s => Number(s['quantity']) <= Number(s['critical_threshold'])));
    this.campaigns.set(value(campaigns).filter(c => c['status'] === 'OPEN'));
    this.notifications.set(newestFirst(value(notifications)));
    this.appointments.set(value(appointments).filter(a => a['status'] === 'BOOKED'));
    // Un service en panne ne doit pas masquer les autres informations.
    if ([alerts, stocks, campaigns, notifications, appointments].some(r => r.status === 'rejected'))
      this.error.set('Certaines informations n’ont pas pu être chargées. Réessayez plus tard.');
  }
  percent(part: unknown, total: unknown): number {
    return Number(total) > 0 ? Math.min(100, Math.round(Number(part) / Number(total) * 100)) : 0;
  }
}

@Component({
  selector: 'app-forbidden',
  imports: [RouterLink],
  template: `
    <h1>Accès refusé</h1>
    <p class="lead">Votre rôle ne permet pas d'ouvrir cette section.</p>
    <a class="button" routerLink="/">Retour à l'accueil</a>
  `,
})
export class ForbiddenPage {}
