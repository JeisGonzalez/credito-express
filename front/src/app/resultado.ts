import { Component, input } from '@angular/core';

import { Evaluacion } from './credit-api';

@Component({
  selector: 'app-resultado',
  template: `
    <div role="status" class="rounded-xl border p-4"
      [class.bg-emerald-50]="resultado().finalStatus === 'Aprobado'"
      [class.border-emerald-200]="resultado().finalStatus === 'Aprobado'"
      [class.bg-red-50]="resultado().finalStatus === 'Rechazado'"
      [class.border-red-200]="resultado().finalStatus === 'Rechazado'"
      [class.bg-amber-50]="resultado().finalStatus === 'Observado'"
      [class.border-amber-200]="resultado().finalStatus === 'Observado'">
      <p class="font-semibold">{{ resultado().finalStatus }}</p>
      <p class="text-sm text-slate-700">Puntaje: {{ resultado().score }} de 100</p>
    </div>
  `,
})
export class Resultado {
  readonly resultado = input.required<Evaluacion>();
}
