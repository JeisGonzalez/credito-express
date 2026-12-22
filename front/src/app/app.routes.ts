import { Routes } from '@angular/router';

import { Pendientes } from './pendientes';
import { Registro } from './registro';

export const routes: Routes = [
  { path: '', component: Registro, title: 'Registrar solicitud | Crédito Express' },
  { path: 'pendientes', component: Pendientes, title: 'Solicitudes pendientes | Crédito Express' },
  { path: '**', redirectTo: '' },
];
