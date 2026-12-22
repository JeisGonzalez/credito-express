import { Component, inject, OnInit, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';

import { Cliente, CreditApi, Evaluacion, mensajeApi, Solicitud } from './credit-api';
import { Resultado } from './resultado';

@Component({
  selector: 'app-registro',
  imports: [ReactiveFormsModule, Resultado],
  templateUrl: './registro.html',
})
export class Registro implements OnInit {
  private readonly api = inject(CreditApi);
  private readonly fb = inject(FormBuilder);

  readonly clientes = signal<Cliente[]>([]);
  readonly solicitud = signal<Solicitud | null>(null);
  readonly resultado = signal<Evaluacion | null>(null);
  readonly cargando = signal(true);
  readonly guardando = signal(false);
  readonly creandoCliente = signal(false);
  readonly mostrarNuevoCliente = signal(false);
  readonly evaluando = signal(false);
  readonly error = signal('');
  readonly errorClientes = signal('');
  readonly errorNuevoCliente = signal('');

  readonly formulario = this.fb.group({
    cliente: this.fb.control<number | null>(null, Validators.required),
    monto: this.fb.control<number | null>(null, [
      Validators.required, Validators.min(0), Validators.max(999999999999.99),
      Validators.pattern(/^\d+(\.\d{1,2})?$/),
    ]),
  });
  readonly formularioCliente = this.fb.nonNullable.group({
    nombre: ['', [Validators.required, Validators.maxLength(120), Validators.pattern(/.*\S.*/)]],
    dni: ['', [Validators.required, Validators.pattern(/^[0-9]{1,30}$/)]],
  });

  ngOnInit() {
    this.cargarClientes();
  }

  cargarClientes() {
    this.cargando.set(true);
    this.errorClientes.set('');
    this.api.clientes().subscribe({
      next: (clientes) => {
        this.clientes.set(clientes);
        this.cargando.set(false);
      },
      error: (error) => {
        this.errorClientes.set(mensajeApi(error, 'No se pudo cargar la lista de clientes.'));
        this.cargando.set(false);
      },
    });
  }

  filtrarDni(input: HTMLInputElement) {
    const original = input.value;
    const dni = original.replace(/[^0-9]/g, '');
    if (dni === original) return;
    const cursor = original.slice(0, input.selectionStart ?? original.length).replace(/[^0-9]/g, '').length;
    this.formularioCliente.controls.dni.setValue(dni);
    input.setSelectionRange(cursor, cursor);
  }

  crearCliente() {
    if (this.formularioCliente.invalid || this.creandoCliente()) {
      this.formularioCliente.markAllAsTouched();
      return;
    }
    this.creandoCliente.set(true);
    this.errorNuevoCliente.set('');
    const datos = this.formularioCliente.getRawValue();
    this.api.crearCliente({ nombre: datos.nombre.trim(), dni: datos.dni }).subscribe({
      next: (cliente) => {
        this.clientes.update((lista) => [...lista, cliente].sort((a, b) => a.nombre.localeCompare(b.nombre)));
        this.formulario.controls.cliente.setValue(cliente.id);
        this.formularioCliente.reset();
        this.mostrarNuevoCliente.set(false);
        this.creandoCliente.set(false);
      },
      error: (error) => {
        this.creandoCliente.set(false);
        this.errorNuevoCliente.set(mensajeApi(error, 'No se pudo crear el cliente.'));
      },
    });
  }

  guardar() {
    const { cliente, monto } = this.formulario.getRawValue();
    if (this.formulario.invalid || cliente === null || monto === null) {
      this.formulario.markAllAsTouched();
      return;
    }
    if (this.guardando() || this.evaluando() || this.solicitud()) return;

    this.error.set('');
    this.guardando.set(true);
    this.api.crearSolicitud(cliente, monto).subscribe({
      next: (solicitud) => {
        this.solicitud.set(solicitud);
        this.guardando.set(false);
      },
      error: (error) => {
        this.error.set(mensajeApi(error, 'No se pudo registrar la solicitud.'));
        this.guardando.set(false);
      },
    });
  }

  evaluar(solicitud: Solicitud) {
    if (this.evaluando() || this.resultado()) return;
    this.error.set('');
    this.evaluando.set(true);
    this.api.evaluar(solicitud).subscribe({
      next: (resultado) => {
        this.resultado.set(resultado);
        this.evaluando.set(false);
      },
      error: (error) => {
        this.error.set(mensajeApi(error, 'No se pudo evaluar la solicitud.'));
        this.evaluando.set(false);
      },
    });
  }

  bloquearSignoMonto(evento: KeyboardEvent | InputEvent | ClipboardEvent) {
    let texto = '';
    if ('key' in evento) texto = evento.key;
    else if ('clipboardData' in evento) texto = evento.clipboardData?.getData('text/plain') ?? '';
    else texto = evento.data ?? '';

    if (/[-−]/.test(texto)) evento.preventDefault();
  }

  limpiarMontoNegativo(input: HTMLInputElement) {
    if (input.valueAsNumber < 0) {
      this.formulario.controls.monto.setValue(null);
    }
  }

  nuevaSolicitud() {
    this.solicitud.set(null);
    this.resultado.set(null);
    this.error.set('');
    this.formulario.reset();
  }
}
