import { Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Feature, Item, SharedSelection } from '../shared/feature';
import { Feedback } from '../shared/feedback';

@Component({
  selector: 'app-resources',
  imports: [FormsModule, Feedback],
  templateUrl: './resources.html',
})
export class ResourcesPage extends Feature {
  private readonly selection = inject(SharedSelection);
  readonly medicines = signal<Item[]>([]);
  readonly campaigns = signal<Item[]>([]);
  readonly manages = this.auth.hasAnyRole(['organisation', 'admin']);
  /** Structures connues : celles qui ont un stock affiché, plus celles créées pendant la session. */
  private readonly created = signal<{ id: string; name: string }[]>([]);
  readonly facilities = computed(() => {
    const known = this.medicines().map(m => ({ id: String(m['facility_id']), name: String(m['facility_name']) }));
    return [...new Map([...this.created(), ...known].map(f => [f.id, f])).values()];
  });
  medicineQuery = '';
  zone = '';
  facility = { name: '', zone: '', lon: 0, lat: 0 };
  medicine = { code: '', name: '' };
  stock = { facilityId: '', code: '', delta: 0, version: 0, seuilCritique: 0 };
  campaign = { besoinId: '', quantiteCible: 1 };
  readonly quantities: Record<string, number> = {};

  async refresh(): Promise<void> {
    this.medicines.set(await this.api.get<Item[]>(
      `/api/resources/medicines?q=${encodeURIComponent(this.medicineQuery)}&zone=${encodeURIComponent(this.zone)}`));
    this.campaigns.set(await this.api.get<Item[]>('/api/resources/campaigns'));
  }
  createFacility(): void { void this.run('Structure créée. Elle est sélectionnée dans « Ajuster le stock ».', async () => {
    const created = await this.api.post<Item>('/api/resources/structures', this.facility);
    this.stock.facilityId = String(created['id'] || ''); this.syncVersion();
    this.created.update(list => [...list, { id: this.stock.facilityId, name: this.facility.name }]); return created;
  }); }
  createMedicine(): void { void this.run('Médicament enregistré.', async () => {
    const created = await this.api.post<Item>('/api/resources/medicines', this.medicine);
    this.stock.code = String(created['code'] || this.medicine.code); this.syncVersion(); return created;
  }); }
  updateStock(): void { void this.run('Stock mis à jour.', async () => {
    const updated = await this.api.patch<Item>(`/api/resources/structures/${encodeURIComponent(this.stock.facilityId)}/stocks/${encodeURIComponent(this.stock.code)}`,
      { delta: this.stock.delta, version: this.stock.version, seuilCritique: this.stock.seuilCritique });
    this.stock.version = Number(updated['version']);
    this.stock.delta = 0;
    return updated;
  }); }
  createCampaign(): void { void this.run('Campagne créée.', () => this.api.post('/api/resources/campaigns', this.campaign)); }
  key(item: Item): string { return String(item['id']); }
  quantity(item: Item): number { return this.quantities[this.key(item)] ?? 1; }
  donate(item: Item): void {
    void this.run('Merci, votre don est enregistré.', () => this.api.post(`/api/resources/campaigns/${this.key(item)}/donations`,
      { quantite: this.quantity(item) }, crypto.randomUUID()));
  }
  changeCampaignStatus(item: Item, status: string): void {
    void this.run('Statut de la campagne modifié.', () => this.api.patch(`/api/resources/campaigns/${this.key(item)}/status`, { status }));
  }
  percent(item: Item): number {
    return Math.min(100, Math.round(Number(item['donated_quantity']) / Number(item['target_quantity']) * 100));
  }
  state(item: Item): { css: string; text: string } {
    if (Number(item['quantity']) === 0) return { css: 'chip warn', text: 'Épuisé' };
    return Number(item['quantity']) <= Number(item['critical_threshold'])
      ? { css: 'chip warn', text: 'Critique' } : { css: 'chip ok', text: 'Disponible' };
  }
  facilityName(): string { return this.facilities().find(f => f.id === this.stock.facilityId)?.name ?? ''; }
  /** L'API exige la version du stock existant, ou 0 pour un médicament encore absent de la structure. */
  syncVersion(): void {
    const existing = this.medicines().find(m => m['facility_id'] === this.stock.facilityId && m['code'] === this.stock.code);
    this.stock.version = Number(existing?.['version'] ?? 0);
    if (existing) this.stock.seuilCritique = Number(existing['critical_threshold']);
  }
  selectMedicine(item: Item): void {
    this.stock.code = String(item['code'] || '');
    this.stock.facilityId = String(item['facility_id'] || '');
    this.stock.delta = 0;
    this.syncVersion();
    this.selection.forecast.codeMedicament = this.stock.code;
    this.selection.forecast.structureId = this.stock.facilityId;
    document.getElementById('stock')?.scrollIntoView({ block: 'nearest' });
  }
}
