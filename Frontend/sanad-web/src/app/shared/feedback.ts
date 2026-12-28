import { Component, input } from '@angular/core';
import { Details } from './details';

@Component({
  selector: 'app-feedback',
  imports: [Details],
  template: `
    @if (notice()) { <p class="notice" role="status">{{ notice() }}</p> }
    @if (error()) { <p class="error" role="alert">{{ error() }}</p> }
    @if (result()) { <section class="panel result"><h2>Résultat</h2><app-details [value]="result()" /></section> }
  `,
})
export class Feedback {
  readonly notice = input('');
  readonly error = input('');
  readonly result = input<unknown>(null);
}
