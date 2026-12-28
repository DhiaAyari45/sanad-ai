import { Component, input } from '@angular/core';

const PATHS: Record<string, string> = {
  home: 'M3 11l9-8 9 8v10h-6v-6H9v6H3z',
  box: 'M3 7l9-4 9 4v10l-9 4-9-4zM3 7l9 4 9-4M12 11v10',
  calendar: 'M4 5h16v16H4zM4 10h16M8 3v4M16 3v4',
  alert: 'M12 3l10 18H2zM12 10v5M12 18v.5',
  message: 'M4 4h16v13H9l-5 4z',
  file: 'M6 2h9l4 4v16H6zM9 11h7M9 15h7',
  shield: 'M12 2l8 4v6c0 5-3.500 8-8 10-4.500-2-8-5-8-10V6zM8 12l3 3 5-6',
  bell: 'M6 17v-6a6 6 0 0 1 12 0v6l2 2H4zM10 21h4',
  spark: 'M12 3v18M3 12h18M6 6l12 12M18 6L6 18',
  menu: 'M4 7h16M4 12h16M4 17h16',
};

/** Icône décorative : le texte voisin (ou un aria-label) porte toujours le sens. */
@Component({
  selector: 'app-icon',
  template: `<svg aria-hidden="true" [attr.width]="size()" [attr.height]="size()" viewBox="0 0 24 24" fill="none"
    stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path [attr.d]="path()"/></svg>`,
})
export class Icon {
  readonly name = input.required<string>();
  readonly size = input(20);
  path(): string { return PATHS[this.name()] ?? ''; }
}
