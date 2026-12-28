import { Component, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Feature, Item } from '../shared/feature';
import { newestFirst } from '../shared/format';
import { Feedback } from '../shared/feedback';

@Component({
  selector: 'app-notifications',
  imports: [FormsModule, Feedback],
  template: `
    <h1>Notifications</h1>
    <app-feedback [notice]="notice()" [error]="error()" [result]="result()" />
    <div class="columns">
      <section class="panel wide"><div class="actions"><button class="secondary" (click)="load()">Actualiser</button>
          <button class="secondary" [disabled]="busy() || !notifications().length" (click)="markNotificationsRead()">Tout marquer comme lu</button></div><br>
        <ul class="rows">@for (item of notifications(); track $index) {
          <li><div class="grow"><strong>{{ item['title'] }}</strong><span class="muted">{{ dateTime(item['createdAt']) }}</span></div>
            <span [class]="tone(item['status'])">{{ label(item['status']) }}</span></li>
        } @empty { <li class="muted">{{ empty('Aucune notification.') }}</li> }</ul></section>
      <section class="panel"><h2>Préférences</h2><label>Canal <select [(ngModel)]="preferences.canalPrefere"><option value="IN_APP">Dans l’application</option><option value="EMAIL">E-mail</option></select></label>
        <label>Langue <input [(ngModel)]="preferences.langue"></label><label class="check"><input type="checkbox" [(ngModel)]="preferences.optIn"> Recevoir les notifications</label>
        <button [disabled]="busy()" (click)="savePreferences()">Enregistrer</button></section>
    </div>
  `,
})
export class NotificationsPage extends Feature {
  readonly notifications = signal<Item[]>([]);
  preferences = { canalPrefere: 'IN_APP', langue: 'fr', optIn: true };

  async refresh(): Promise<void> { this.notifications.set(newestFirst(await this.api.get<Item[]>('/api/notifications/me'))); }
  savePreferences(): void { void this.run('Préférences enregistrées.', () => this.api.put('/api/notifications/preferences', this.preferences)); }
  markNotificationsRead(): void { void this.run('Notifications marquées comme lues.', () => this.api.post('/api/notifications/me/read-all', {})); }
}
