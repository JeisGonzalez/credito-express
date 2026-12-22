import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';

export interface Cliente {
  id: number;
  nombre: string;
  dni: string;
}

export type Decision = 'Aprobado' | 'Rechazado' | 'Observado';

export interface Evaluacion {
  ticketId: string;
  score: number;
  finalStatus: Decision;
}

export interface Solicitud {
  id: number;
  cliente: Cliente;
  monto: string;
  folio: string;
  score: number | null;
  estado: 'Pendiente' | Decision;
  creada_en: string;
  fecha_respuesta: string | null;
  procesado: boolean;
  api_retries: number;
}

@Injectable({ providedIn: 'root' })
export class CreditApi {
  private readonly http = inject(HttpClient);

  clientes() {
    return this.http.get<Cliente[]>('/api/clients/');
  }

  crearCliente(datos: Pick<Cliente, 'nombre' | 'dni'>) {
    return this.http.post<Cliente>('/api/clients/', datos);
  }

  pendientes() {
    return this.http.get<Solicitud[]>('/api/requests/', { params: { processed: 'false' } });
  }

  crearSolicitud(cliente: number, monto: number) {
    return this.http.post<Solicitud>('/api/requests/', { cliente, monto });
  }

  evaluar(solicitud: Solicitud) {
    return this.http.post<Evaluacion>('/api/credit/process', {
      ticketId: String(solicitud.id),
      dni: solicitud.cliente.dni,
      monto: Number(solicitud.monto),
    });
  }
}

export function mensajeApi(error: unknown, alternativa: string): string {
  if (!(error instanceof HttpErrorResponse)) return alternativa;
  if (error.status === 0 || error.status === 502 || error.status === 503) {
    return 'No se pudo conectar con la API. Comprueba que Django esté en ejecución.';
  }

  if (error.status >= 200 && error.status < 300) {
    return 'La API devolvió una respuesta inesperada. Revisa la conexión con Django.';
  }

  const cuerpo: unknown = error.error;
  if (typeof cuerpo !== 'object' || cuerpo === null) return alternativa;

  for (const campo of ['message', 'detail'] as const) {
    const mensaje = (cuerpo as Record<string, unknown>)[campo];
    if (typeof mensaje === 'string' && mensaje.trim()) return mensaje;
  }

  for (const valor of Object.values(cuerpo)) {
    if (Array.isArray(valor) && typeof valor[0] === 'string') return valor[0];
  }
  return alternativa;
}
