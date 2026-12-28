import { Component, computed, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Feature, Item } from '../shared/feature';
import { Feedback } from '../shared/feedback';

@Component({
  selector: 'app-consultations',
  imports: [FormsModule, Feedback],
  templateUrl: './consultations.html',
})
export class ConsultationsPage extends Feature {
  readonly slots = signal<Item[]>([]);
  readonly appointments = signal<Item[]>([]);
  readonly days = computed(() => {
    const groups = new Map<string, Item[]>();
    for (const slot of this.slots()) {
      const name = this.day(slot['debut']);
      groups.set(name, [...(groups.get(name) ?? []), slot]);
    }
    return [...groups].map(([name, slots]) => ({ name, slots }));
  });
  /** Rendez-vous de la consultation ouverte et messages envoyés depuis cet écran (l'API ne permet pas de les relire). */
  readonly current = signal<Item | null>(null);
  readonly sent = signal<Item[]>([]);
  readonly videoUrl = signal('');
  slot = { debut: '', fin: '' };
  appointment = { creneauId: '' };
  sessionId = '';
  sessionMessage = '';
  prescription = { codeMedicament: '', quantite: 1, instructions: '' };

  async refresh(): Promise<void> {
    this.slots.set(await this.api.get<Item[]>('/api/consultations/slots'));
    if (!this.slots().some(s => s['id'] === this.appointment.creneauId)) this.appointment.creneauId = '';
    this.appointments.set(await this.api.get<Item[]>('/api/consultations/appointments'));
  }
  createSlot(): void {
    const debut = new Date(this.slot.debut), fin = new Date(this.slot.fin);
    if (!(fin > debut)) { this.error.set('La fin doit être après le début.'); return; }
    // L'API interprète une date sans fuseau comme UTC : on envoie l'instant exact choisi en heure locale.
    void this.run('Créneau ajouté.', () => this.api.post('/api/consultations/slots',
      { debut: debut.toISOString(), fin: fin.toISOString() }));
  }
  book(): void { void this.run('Rendez-vous réservé.', () =>
    this.api.post('/api/consultations/appointments', this.appointment, crypto.randomUUID())); }
  selectedSlot(): Item | undefined { return this.slots().find(s => s['id'] === this.appointment.creneauId); }
  cancelAppointment(item: Item): void {
    void this.run('Rendez-vous annulé.', () => this.api.delete(`/api/consultations/appointments/${item['id']}`));
  }
  openSession(item: Item): void { void this.run('Consultation ouverte.', async () => {
    const created = await this.api.post<Item>(`/api/consultations/appointments/${item['id']}/session`, {});
    this.sessionId = String(created['id'] || '');
    this.videoUrl.set(String(created['jitsi_url'] || ''));
    this.current.set(item); this.sent.set([]); return created;
  }); }
  /** Le patient autorise le praticien de ce rendez-vous à lire son historique. */
  allowHistory(): void {
    void this.run('Accès à votre historique autorisé pour ce praticien.', () => this.api.post('/api/accreditation/consents',
      { beneficiaireSub: this.current()?.['practitioner_sub'], portee: 'HISTORIQUE' }), true);
  }
  readSessionHistory(): void {
    void this.view(() => this.api.get(`/api/consultations/sessions/${this.sessionId}/history`));
  }
  sendSessionMessage(): void {
    void this.run('Message envoyé.', async () => {
      const message = await this.api.post<Item>(`/api/consultations/sessions/${this.sessionId}/messages`, { content: this.sessionMessage });
      this.sent.update(list => [...list, message]); this.sessionMessage = ''; return message;
    });
  }
  prescribe(): void {
    void this.run('Ordonnance enregistrée.', () => this.api.post(`/api/consultations/sessions/${this.sessionId}/prescriptions`, this.prescription));
  }
  selectSlot(id: unknown): void { this.appointment.creneauId = String(id || ''); }
}
