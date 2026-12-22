import { DatePipe, DecimalPipe } from '@angular/common';
import { Component, inject, OnInit, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { CreditApi, Evaluacion, mensajeApi, Solicitud } from './credit-api';
import { Resultado } from './resultado';

@Component({
  selector: 'app-pendientes',
  imports: [DatePipe, DecimalPipe, RouterLink, Resultado],
  templateUrl: './pendientes.html',
})
export class Pendientes implements OnInit {
  private readonly api = inject(CreditApi);

  readonly solicitudes = signal<Solicitud[]>([]);
  readonly cargando = signal(true);
  readonly evaluando = signal<number | null>(null);
  readonly error = signal('');
  readonly resultado = signal<Evaluacion | null>(null);

  ngOnInit() {
    this.cargar();
  }

  cargar(limpiarError = true) {
    this.cargando.set(true);
    if (limpiarError) this.error.set('');
    this.api.pendientes().subscribe({
      next: (solicitudes) => {
        this.solicitudes.set(solicitudes);
        this.cargando.set(false);
      },
      error: (error) => {
        this.error.set(mensajeApi(error, 'No se pudo cargar el historial.'));
        this.cargando.set(false);
      },
    });
  }

  evaluar(solicitud: Solicitud) {
    if (this.evaluando() !== null || this.cargando()) return;
    this.resultado.set(null);
    this.error.set('');
    this.evaluando.set(solicitud.id);
    this.api.evaluar(solicitud).subscribe({
      next: (resultado) => {
        this.resultado.set(resultado);
        this.solicitudes.update((items) => items.filter((item) => item.id !== solicitud.id));
        this.evaluando.set(null);
        this.cargar();
      },
      error: (error) => {
        this.error.set(mensajeApi(error, 'No se pudo evaluar la solicitud.'));
        this.evaluando.set(null);
        this.cargar(false);
      },
    });
  }
}
