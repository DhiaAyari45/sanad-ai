import { Component, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Feature, Item } from '../shared/feature';
import { newestFirst } from '../shared/format';
import { Feedback } from '../shared/feedback';

@Component({
  selector: 'app-emergencies',
  imports: [FormsModule, Feedback],
  templateUrl: './emergencies.html',
})
export class EmergenciesPage extends Feature {
  readonly alerts = signal<Item[]>([]);
  readonly selected = signal<Item | null>(null);
  readonly coordinates = this.auth.hasAnyRole(['coordinateur', 'admin']);
  alert = { patientSub: '', lon: 0, lat: 0, priorite: 'HIGH' };
  alertId = '';
  alertPatch = { version: 0 };
  readonly groups = ['O+', 'O-', 'A+', 'A-', 'B+', 'B-', 'AB+', 'AB-'];
  need = { codeMedicament: '', quantite: 1 };
  intervention = { structureId: '', description: '' };
  donor = { lon: 0, lat: 0, groupeSanguin: 'O+', disponible: true };

  async refresh(): Promise<void> {
    const alerts = await this.api.get<Item[]>('/api/emergencies/alerts');
    this.alerts.set(newestFirst(alerts));
    const current = alerts.find(a => a['_id'] === this.alertId);
    if (current) this.selectAlert(current);
  }
  createAlert(): void { void this.run('Alerte créée.', async () => {
    const created = await this.api.post<Item>('/api/emergencies/alerts', this.alert);
    this.alertId = String(created['_id'] || created['id'] || ''); return created;
  }); }
  updateAlert(status: string): void {
    void this.run('Statut de l’alerte modifié.', () => this.api.patch(`/api/emergencies/alerts/${this.alertId}`,
      { status, version: this.alertPatch.version }));
  }
  addNeed(): void { void this.run('Besoin ajouté. Son identifiant permet de lancer une campagne de dons.',
    () => this.api.post(`/api/emergencies/alerts/${this.alertId}/needs`, this.need), true); }
  addIntervention(): void {
    void this.run('Intervention affectée.', () => this.api.post(`/api/emergencies/alerts/${this.alertId}/interventions`, this.intervention));
  }
  updateDonor(): void { void this.run('Disponibilité enregistrée.', () => this.api.put('/api/emergencies/donors/me', this.donor)); }
  findMatches(): void { void this.view(() => this.api.get(`/api/emergencies/alerts/${this.alertId}/matches`)); }
  selectAlert(item: Item): void {
    this.alertId = String(item['_id'] || item['id'] || '');
    this.selected.set(item);
    this.alertPatch.version = Number(item['version'] || 0);
  }
}
