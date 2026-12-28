/** Libellés français des codes renvoyés par l'API et mise en forme des dates. */
const LABELS: Record<string, string> = {
  OPEN: 'Ouverte', SUSPENDED: 'Suspendue', CLOSED: 'Clôturée', IN_PROGRESS: 'En cours', RESOLVED: 'Résolue',
  CANCELLED: 'Annulé', BOOKED: 'Confirmé', PENDING: 'En attente', APPROVED: 'Approuvé', REJECTED: 'Refusé',
  LOW: 'Basse', MEDIUM: 'Moyenne', HIGH: 'Haute', CRITICAL: 'Critique', READ: 'Lue', UNREAD: 'Non lue',
  PRATICIEN: 'Praticien', ORGANISATION: 'Organisation', DOSSIER: 'Dossier médical', HISTORIQUE: 'Historique',
  CONTEXTE_IA: 'Contexte pour l’IA', PRESCRIPTIONS: 'Ordonnances', GROUPE_SANGUIN: 'Groupe sanguin',
  CONSENT_REQUIRED: 'Le patient n’a pas donné son accord', NO_RECORD: 'Aucun dossier', UNAVAILABLE: 'Indisponible',
};
const TONES: Record<string, string> = {
  CRITICAL: 'warn', HIGH: 'warn', SUSPENDED: 'warn', REJECTED: 'warn', CANCELLED: 'muted', CLOSED: 'muted', READ: 'muted',
  LOW: 'muted', RESOLVED: 'ok', BOOKED: 'ok', APPROVED: 'ok',
};

export function label(code: unknown): string { return LABELS[String(code)] ?? String(code ?? ''); }
export function tone(code: unknown): string { return `chip ${TONES[String(code)] ?? 'info'}`; }

function format(value: unknown, options: Intl.DateTimeFormatOptions): string {
  if (value === null || value === undefined || value === '') return '';
  const date = new Date(value as string | number);
  return Number.isNaN(date.getTime()) ? String(value) : new Intl.DateTimeFormat('fr-FR', options).format(date);
}
export const day = (value: unknown): string => format(value, { weekday: 'long', day: 'numeric', month: 'long' });
export const time = (value: unknown): string => format(value, { hour: '2-digit', minute: '2-digit' });
export const dateTime = (value: unknown): string =>
  format(value, { day: 'numeric', month: 'long', hour: '2-digit', minute: '2-digit' });

export function newestFirst<T extends Record<string, unknown>>(items: T[]): T[] {
  return [...items].sort((a, b) => String(b['createdAt'] ?? '').localeCompare(String(a['createdAt'] ?? '')));
}
