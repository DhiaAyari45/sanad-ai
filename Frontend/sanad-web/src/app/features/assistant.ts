import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Feature, Item, SharedSelection } from '../shared/feature';
import { Feedback } from '../shared/feedback';

@Component({
  selector: 'app-assistant',
  imports: [FormsModule, Feedback],
  template: `
    <h1>Assistance IA</h1>
    <app-feedback [notice]="notice()" [error]="error()" [result]="result()" />
    <div class="columns">
      @if (auth.hasRole('patient')) {
        <section class="panel wide"><h2>Décrire mes symptômes</h2><p class="muted">Les symptômes sont préparés pour une revue par un praticien. Aucune décision médicale automatique n’est prise.</p>
          <label>Symptômes <textarea [(ngModel)]="triageSymptoms"></textarea></label><button [disabled]="busy() || !triageSymptoms.trim()" (click)="createTriage()">Demander une revue</button>
          <hr><label>Numéro de la demande <input [(ngModel)]="triageId"></label><button class="secondary" [disabled]="busy() || !triageId" (click)="getTriage()">Voir le résultat</button></section>
      }
      <section class="panel"><h2>Prévision de rupture</h2>
        <label>Médicament et structure <select [ngModel]="choice()" (ngModelChange)="choose($event)"><option value="">Choisir…</option>
          @for (item of medicines(); track $index) { <option [value]="item['code'] + '|' + item['facility_id']">{{ item['name'] }}, {{ item['facility_name'] }}</option> }</select></label>
        <button [disabled]="busy() || !forecast.codeMedicament || !forecast.structureId" (click)="getForecast()">Estimer</button></section>
    </div>
  `,
})
export class AssistantPage extends Feature {
  readonly forecast = inject(SharedSelection).forecast;
  triageSymptoms = '';
  triageId = '';

  readonly medicines = signal<Item[]>([]);

  async refresh(): Promise<void> { this.medicines.set(await this.api.get<Item[]>('/api/resources/medicines?q=&zone=')); }
  choice(): string { return this.forecast.codeMedicament ? `${this.forecast.codeMedicament}|${this.forecast.structureId}` : ''; }
  choose(value: string): void {
    const [code = '', structure = ''] = value.split('|');
    this.forecast.codeMedicament = code; this.forecast.structureId = structure;
  }
  createTriage(): void { void this.run('Demande envoyée. Le résultat sera disponible dans quelques instants.', async () => {
    const created = await this.api.post<Item>('/api/ai/triages', { symptomes: this.triageSymptoms });
    this.triageId = String(created['id'] || ''); return created;
  }); }
  getTriage(): void {
    if (!this.triageId) { this.notice.set(''); this.error.set('Demandez d’abord une revue ou saisissez un identifiant de triage.'); return; }
    void this.view(() => this.api.get(`/api/ai/triages/${encodeURIComponent(this.triageId)}`));
  }
  getForecast(): void {
    void this.view(() => this.api.get(`/api/ai/shortage-forecasts?codeMedicament=${
      encodeURIComponent(this.forecast.codeMedicament)}&structureId=${encodeURIComponent(this.forecast.structureId)}`));
  }
}
