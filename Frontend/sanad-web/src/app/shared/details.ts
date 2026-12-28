import { Component, computed, input } from '@angular/core';
import { dateTime, label } from './format';

const NAMES: Record<string, string> = {
  _id: 'Identifiant', id: 'Identifiant', status: 'Statut', created_at: 'Créé le', createdAt: 'Créé le', updatedAt: 'Mis à jour le',
  groupeSanguin: 'Groupe sanguin', allergies: 'Allergies', antecedents: 'Antécédents', notes: 'Notes', at: 'Date',
  purpose: 'Élément consulté', actorSub: 'Consulté par', patientSub: 'Patient', patient_sub: 'Patient',
  practitionerSub: 'Praticien', practitioner_sub: 'Praticien', medicineCode: 'Médicament', codeMedicament: 'Médicament',
  medicine_code: 'Médicament', quantity: 'Quantité', quantite: 'Quantité', instructions: 'Instructions',
  donorSub: 'Donneur', distanceKm: 'Distance (km)', structureId: 'Structure', alertId: 'Alerte', suggestion: 'Suggestion',
  observedAt: 'Observé le', estimatedDaysRemaining: 'Jours restants estimés', confidence: 'Fiabilité', method: 'Méthode',
  historyAvailable: 'Historique disponible', history: 'Historique', reason: 'Motif', prescriptionId: 'Ordonnance',
  sessionId: 'Consultation', issuedAt: 'Prescrit le', description: 'Description', documentId: 'Document',
};

/** Affiche une réponse de l'API sous forme lisible (libellé : valeur), listes et objets imbriqués compris. */
@Component({
  selector: 'app-details',
  template: `
    @if (isList()) {
      @for (item of list(); track $index) { <div class="details-item"><app-details [value]="item" /></div> }
      @empty { <span class="muted">Aucun élément</span> }
    } @else if (isObject()) {
      <dl>@for (entry of entries(); track entry.key) {
        <div><dt>{{ entry.name }}</dt><dd><app-details [value]="entry.value" [field]="entry.key" /></dd></div>
      }</dl>
    } @else { {{ text() }} }
  `,
})
export class Details {
  readonly value = input<unknown>(null);
  readonly field = input('');
  readonly isList = computed(() => Array.isArray(this.value()));
  readonly isObject = computed(() => typeof this.value() === 'object' && this.value() !== null);
  readonly list = computed(() => this.value() as unknown[]);
  readonly entries = computed(() => Object.entries(this.value() as Record<string, unknown>)
    .filter(([, value]) => value !== null && value !== '')
    .map(([key, value]) => ({ key, value, name: NAMES[key] ?? key })));
  readonly text = computed(() => {
    const value = this.value();
    if (value === null || value === undefined) return '';
    if (typeof value === 'boolean') return value ? 'Oui' : 'Non';
    if (this.field() === 'distanceKm') return Number(value).toFixed(1);
    if (/(_at|At)$|^at$/.test(this.field())) return dateTime(value);
    return label(value);
  });
}
