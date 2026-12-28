import { Component } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Feature, Item } from '../shared/feature';
import { Feedback } from '../shared/feedback';

@Component({
  selector: 'app-records',
  imports: [FormsModule, Feedback],
  templateUrl: './records.html',
})
export class RecordsPage extends Feature {
  recordPatient = '';
  record = { groupeSanguin: '', allergies: '', antecedents: '', notes: '' };
  consent = { beneficiaireSub: '', portee: 'DOSSIER' };
  consentId = '';

  async refresh(): Promise<void> { /* Aucune donnée chargée automatiquement : chaque lecture est journalisée. */ }
  private patient(): string { return encodeURIComponent(this.recordPatient || this.auth.subject()); }
  readRecord(): void { void this.view(async () => {
    const own = !this.recordPatient || this.recordPatient === this.auth.subject();
    const record = await this.api.get<Item>(`/api/records/${this.patient()}`);
    // Pré-remplit le formulaire : l'enregistrement remplace tout le dossier.
    const list = (value: unknown): string => Array.isArray(value) ? value.join(', ') : '';
    if (own) this.record = {
      groupeSanguin: String(record['groupeSanguin'] ?? ''), allergies: list(record['allergies']),
      antecedents: list(record['antecedents']), notes: String(record['notes'] ?? ''),
    };
    return record;
  }); }
  readPrescriptions(): void { void this.view(() => this.api.get(`/api/records/${this.patient()}/prescriptions`)); }
  saveRecord(): void {
    void this.run('Dossier enregistré.', () => this.api.put('/api/records/me', {
      groupeSanguin: this.record.groupeSanguin,
      allergies: this.record.allergies.split(',').map(v => v.trim()).filter(Boolean),
      antecedents: this.record.antecedents.split(',').map(v => v.trim()).filter(Boolean),
      notes: this.record.notes,
    }));
  }
  readAccessLog(): void { void this.view(() => this.api.get(`/api/records/${this.auth.subject()}/access-log`)); }
  giveConsent(): void { void this.run('Accès accordé.', async () => {
    const created = await this.api.post<Item>('/api/accreditation/consents', this.consent);
    this.consentId = String(created['id'] || ''); return created;
  }); }
  revokeConsent(): void { void this.run('Accès retiré.', () => this.api.delete(`/api/accreditation/consents/${this.consentId}`)); }
}
