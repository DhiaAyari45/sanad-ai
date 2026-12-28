import { Component, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Feature, Item } from '../shared/feature';
import { Feedback } from '../shared/feedback';

interface Dossier { dossier: Item; justificatifs: Item[]; decisions: Item[] }

@Component({
  selector: 'app-accreditation',
  imports: [FormsModule, Feedback],
  templateUrl: './accreditation.html',
})
export class AccreditationPage extends Feature {
  readonly dossiers = signal<Item[]>([]);
  // Catégorie par défaut selon le rôle : une organisation ne peut ouvrir qu'un dossier ORGANISATION.
  accreditationCategory = this.auth.hasRole('praticien') ? 'PRATICIEN' : 'ORGANISATION';
  readonly selected = signal<Dossier | null>(null);
  proofFile: File | null = null;
  motif = '';

  async refresh(): Promise<void> {
    this.dossiers.set(await this.api.get<Item[]>('/api/accreditation/dossiers'));
    const id = this.selected()?.dossier['id'];
    if (id) await this.open(id);
  }
  private async open(id: unknown): Promise<void> {
    this.selected.set(await this.api.get<Dossier>(`/api/accreditation/dossiers/${id}`));
  }
  selectDossier(id: unknown): void { this.motif = ''; void this.view(async () => { await this.open(id); return null; }); }
  openAccreditation(): void { void this.run('Dossier ouvert. Ajoutez maintenant vos justificatifs.', async () => {
    const created = await this.api.post<Item>('/api/accreditation/dossiers', { categorie: this.accreditationCategory });
    await this.open(created['id']); return created;
  }); }
  private url(proof?: Item): string {
    const base = `/api/accreditation/dossiers/${this.selected()?.dossier['id']}`;
    return proof ? `${base}/justificatifs/${proof['id']}` : base;
  }
  selectProof(event: Event): void { this.proofFile = (event.target as HTMLInputElement).files?.[0] || null; }
  uploadProof(input: HTMLInputElement): void {
    const file = this.proofFile;
    if (!file) { this.error.set('Sélectionnez un fichier.'); return; }
    void this.run('Justificatif ajouté.', async () => {
      const created = await this.api.upload<Item>(`${this.url()}/justificatifs`, file);
      this.proofFile = null; input.value = ''; return created;
    });
  }
  downloadProof(proof: Item): void {
    this.busy.set(true); this.notice.set(''); this.error.set('');
    void this.api.download(`${this.url(proof)}/download`)
      .then(blob => {
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url; link.download = String(proof['file_name'] || 'justificatif.bin'); link.click();
        window.setTimeout(() => URL.revokeObjectURL(url), 1000);
        this.notice.set('Justificatif téléchargé.');
      })
      .catch(e => this.fail(e))
      .finally(() => this.busy.set(false));
  }
  analyzeProof(proof: Item): void {
    void this.run('Document analysé.', () => this.api.post(`${this.url(proof)}/analyze`, {}), true);
  }
  decide(verdict: string): void {
    void this.run('Décision enregistrée.', () => this.api.post(`${this.url()}/decisions`, { verdict, motif: this.motif }));
  }
}
