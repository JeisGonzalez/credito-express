from django.contrib import admin
from .models import Cliente, SolicitudCredito


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ("id", "nombre", "dni")
    search_fields = ("nombre", "dni")
    readonly_fields = ("id",)
    fieldsets = (
        ("Clientes_DB", {
            "fields": ("id", "nombre", "dni"),
            "description": "El ID lo asigna Django de forma automática. Las solicitudes lo usan para vincularse al cliente.",
        }),
    )


@admin.register(SolicitudCredito)
class SolicitudCreditoAdmin(admin.ModelAdmin):
    list_display = (
        "folio", "cliente", "monto", "estado", "score", "procesado",
        "api_retries", "creada_en", "fecha_respuesta",
    )
    list_filter = ("estado", "procesado")
    search_fields = ("folio", "cliente__nombre", "cliente__dni")
    list_select_related = ("cliente",)
    readonly_fields = (
        "id", "cliente", "monto", "score", "estado", "folio", "fecha_respuesta",
        "procesado", "callback_result", "api_retries", "creada_en", "evaluando_desde",
    )
    fieldsets = (
        ("Solicitudes_Credito", {
            "fields": ("cliente", "monto", "score", "estado", "folio", "fecha_respuesta"),
            "description": "Campos de la primera sección del reto. Cliente es la clave foránea equivalente al lookup de SharePoint.",
        }),
        ("Campos del flujo de evaluación", {
            "fields": ("procesado", "callback_result", "api_retries"),
            "description": (
                "Procesado permite filtrar los pendientes. Callback result conserva el JSON de la última evaluación. "
                "Api retries cuenta los intentos que terminaron sin score."
            ),
        }),
        ("Datos internos de Django", {
            "fields": ("id", "creada_en", "evaluando_desde"),
            "description": (
                "El ID viaja como ticketId para identificar la solicitud. Creada en registra el alta y aporta "
                "el año del folio. Evaluando desde marca cuándo empezó el intento activo para evitar evaluaciones simultáneas."
            ),
        }),
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
