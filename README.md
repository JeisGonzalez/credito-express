# Crédito Express | Reto técnico Hybrid Developer Junior

Este repositorio contiene la entrega de Crédito Express, el ejercicio de registro y evaluación de solicitudes de crédito de la prueba técnica de Aval para el perfil Hybrid Developer Junior. 

La solución se presenta para su revisión, calificación y sustentación dentro del proceso de selección.

 El flujo del enunciado se implementó con Django REST Framework, PostgreSQL, Angular y Tailwind como alternativa tecnológica, usando datos ficticios y reglas de evaluación simuladas.

## Requerimientos y alternativa seleccionada

| Sección | Requerimiento Técnico | Alternativa seleccionada |
| --- | --- | --- |
| 1. SharePoint (DB) | Estructura de Datos - 2 listas | PostgreSQL con las tablas `Cliente` y `SolicitudCredito`. Una clave foránea vincula la solicitud con su cliente. |
| 2. Power Apps | Interfaz de Usuario | Angular y Tailwind CSS. El asesor registra la solicitud, consulta los pendientes y recibe el resultado de la evaluación. |
| 3. Power Automate | Orquestación de Flujos | Django genera el folio al crear la solicitud y guarda el resultado al terminar la evaluación. Si el intento falla sin score, conserva la solicitud pendiente e incrementa el contador. |
| 4. Backend (Cloudflare Worker – TypeScript) | API en Node.js/TS | API REST en Python con Django REST Framework. Conserva `POST /api/credit/process` y publica el esquema OpenAPI y Swagger UI. Despliegue en Vercel. |

## Arquitectura

```mermaid
flowchart LR
    Asesor["Asesor de crédito"] -->|"Registra y evalúa solicitudes"| Front["Angular + Tailwind CSS<br/>Registro y pendientes"]
    Front -->|"Peticiones HTTP con JSON"| API["Django REST Framework<br/>Vistas, validación y evaluación"]
    API -->|"Resultados y errores en JSON"| Front
    API <-->|"Django ORM y psycopg"| DB[("PostgreSQL<br/>Cliente y SolicitudCredito")]
```

Angular llama a la API mediante un servicio HTTP. Django concentra las reglas de negocio y accede a PostgreSQL. El contrato se puede consultar en `/api/schema/` y probar desde `/api/docs/`.

## Flujo de una solicitud

```mermaid
flowchart TD
    Inicio["Abrir Registro"] --> Cliente{"¿El cliente ya existe?"}
    Cliente -->|"Sí"| Seleccionar["Seleccionar cliente"]
    Cliente -->|"No"| CrearCliente["Registrar cliente"]
    CrearCliente --> Seleccionar
    Seleccionar --> Guardar["Ingresar monto y guardar solicitud"]
    Guardar --> Folio["Django guarda la solicitud pendiente y asigna el folio"]
    Folio --> Esperar{"¿Evaluar ahora?"}
    Esperar -->|"Sí"| Evaluar["POST /api/credit/process"]
    Esperar -->|"No"| Pendientes["Consultar la pantalla Pendientes"]
    Pendientes -->|"Pulsar Evaluar"| Evaluar
    Evaluar --> Validar{"¿Ticket, DNI y monto válidos?"}
    Validar -->|"No"| ErrorDatos["Mostrar error de validación"]
    Validar -->|"Sí"| Simular["Simular espera de 6 a 10 segundos"]
    Simular --> Fallo{"¿Ocurre el fallo simulado?"}
    Fallo -->|"Sí, 1 % por intento"| Reintento["Guardar fallo, incrementar contador y devolver 500"]
    Reintento --> Pendientes
    Fallo -->|"No"| Score["Calcular score y decidir el estado"]
    Score --> GuardarResultado["Guardar el resultado y marcar la solicitud como procesada"]
    GuardarResultado --> Mostrar["Devolver 200 y mostrar Aprobado, Rechazado u Observado"]
```

La creación y la evaluación son operaciones separadas. Registrar una solicitud permite dejarla pendiente y retomarla desde la lista. La evaluación mantiene abierta la petición mientras se simula el retardo y guarda el resultado antes de responder. Una solicitud rechazada también queda procesada porque tiene una decisión. El fallo simulado conserva la solicitud pendiente para que se pueda reintentar.

## Justificación técnica

### Django y Django REST Framework

- Reducen el tiempo de desarrollo con modelos, migraciones, panel administrativo y herramientas para construir la API.
- Las vistas de función facilitan seguir el recorrido de cada petición. [Vistas en Django REST Framework](https://www.django-rest-framework.org/api-guide/views/)
- Los serializers validan los datos de entrada antes de guardar o evaluar una solicitud.
- Las transacciones permiten guardar la solicitud y su folio como una sola operación. [Transacciones en Django](https://docs.djangoproject.com/en/5.2/topics/db/transactions/)

### PostgreSQL

- Las claves foráneas garantizan que cada solicitud esté vinculada a un cliente existente.
- El tipo decimal conserva la precisión del monto.
- Las restricciones de la base impiden guardar montos negativos o puntajes fuera de rango. [Restricciones en PostgreSQL](https://www.postgresql.org/docs/current/ddl-constraints.html)

### Angular y Tailwind CSS

- Los formularios reactivos permiten validar los campos antes de enviar la solicitud. [Formularios reactivos en Angular](https://angular.dev/guide/forms/reactive-forms)
- `HttpClient` permite concentrar en un servicio las llamadas que usan Registro y Pendientes.
- Tailwind CSS permite mantener estilos consistentes y adaptar la interfaz a distintos tamaños de pantalla. [Tailwind en Angular](https://angular.dev/guide/tailwind)

### Vercel

- **Backend Django.** La API está desplegada en Vercel y usa PostgreSQL en Neon. [Swagger UI](https://credito-express-api.vercel.app/api/docs/) · [Esquema OpenAPI](https://credito-express-api.vercel.app/api/schema/)
- **Frontend Angular.** La interfaz está desplegada en un proyecto independiente de Vercel. Las peticiones a `/api` se redirigen al backend de Django. [Abrir Crédito Express](https://credito-express-kappa.vercel.app/)
