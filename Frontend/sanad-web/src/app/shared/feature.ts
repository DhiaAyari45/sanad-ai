import { Directive, inject, Injectable, OnInit, signal } from '@angular/core';
import { ApiService } from '../api';
import { AuthService } from '../auth';
import { dateTime, day, label, time, tone } from './format';

export type Item = Record<string, unknown>;

/** Sélection partagée entre la page Ressources et la page Assistance IA (prévision de rupture). */
@Injectable({ providedIn: 'root' })
export class SharedSelection {
  readonly forecast = { codeMedicament: '', structureId: '' };
}

/** Comportement commun des pages : chargement initial, actions avec retour et gestion d'erreur. */
@Directive()
export abstract class Feature implements OnInit {
  protected readonly api = inject(ApiService);
  readonly auth = inject(AuthService);
  readonly busy = signal(false);
  /** État du chargement initial : évite d'annoncer une liste vide avant la réponse du serveur. */
  readonly loaded = signal(false);
  private readonly loadFailed = signal(false);
  readonly notice = signal('');
  readonly error = signal('');
  readonly result = signal<unknown>(null);
  // Mise en forme utilisée par les gabarits.
  readonly label = label;
  readonly tone = tone;
  readonly day = day;
  readonly time = time;
  readonly dateTime = dateTime;

  abstract refresh(): Promise<void>;

  ngOnInit(): void { void this.load(); }

  async load(): Promise<void> {
    try { await this.refresh(); this.loadFailed.set(false); }
    catch (e) { this.loadFailed.set(true); this.fail(e); }
    finally { this.loaded.set(true); }
  }

  /** Action qui modifie des données : confirme l'opération puis recharge la page. `show` affiche aussi la réponse. */
  async run(done: string, action: () => Promise<unknown>, show = false): Promise<void> {
    this.busy.set(true); this.notice.set(''); this.error.set(''); this.result.set(null);
    try {
      const response = await action();
      if (show) this.result.set(response);
      this.notice.set(done);
      await this.refresh();
    } catch (e) { this.fail(e); }
    finally { this.busy.set(false); }
  }

  /** Lecture simple : affiche le résultat sans message de confirmation ni rechargement. */
  async view(action: () => Promise<unknown>): Promise<void> {
    this.busy.set(true); this.notice.set(''); this.error.set(''); this.result.set(null);
    try { this.result.set(await action()); }
    catch (e) { this.fail(e); }
    finally { this.busy.set(false); }
  }

  /** Position de l'appareil, si l'utilisateur l'autorise. */
  locate(target: { lon: number; lat: number }): void {
    this.error.set('');
    if (!navigator.geolocation) { this.error.set('Position indisponible sur cet appareil.'); return; }
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => {
        target.lon = Number(coords.longitude.toFixed(5)); target.lat = Number(coords.latitude.toFixed(5));
        this.notice.set('Position ajoutée au formulaire.');
      },
      () => this.error.set('Position refusée ou indisponible. Saisissez la longitude et la latitude.'));
  }

  empty(text: string): string {
    return !this.loaded() ? 'Chargement…' : this.loadFailed() ? 'Données non chargées.' : text;
  }

  shortId(id: unknown): string { return String(id || '').slice(0, 8); }

  /** Message lisible pour l'utilisateur ; jamais le texte technique d'Angular (« Http failure response… »). */
  protected fail(e: unknown): void {
    const error = e as { error?: unknown; status?: number };
    const body = error.error as { detail?: unknown; message?: unknown } | null | undefined;
    const raw = typeof body === 'object' && body ? (body.detail ?? body.message) : undefined;
    const detail = typeof raw === 'string' && raw.trim() ? raw.trim() : '';
    const messages: Record<number, string> = {
      0: 'Service injoignable. Vérifiez votre connexion puis réessayez.',
      401: 'Votre session a expiré. Reconnectez-vous.',
      403: 'Accès refusé : votre rôle ou le consentement du patient ne permet pas cette action.',
      404: 'Élément introuvable.',
    };
    const status = error.status ?? -1;
    if (status in messages) this.error.set(messages[status]);
    else if (status >= 500) this.error.set('Le service a rencontré une erreur. Réessayez plus tard.');
    else if (detail) this.error.set(detail);
    else if (status >= 400) this.error.set('La demande est invalide. Vérifiez les champs saisis.');
    else this.error.set('Une erreur inattendue est survenue.');
  }
}
