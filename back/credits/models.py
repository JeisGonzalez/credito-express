from decimal import Decimal
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models


class Cliente(models.Model):
    nombre = models.CharField(max_length=120)
    dni = models.CharField(max_length=30, unique=True, validators=[RegexValidator(r"\A[0-9]+\Z", "El DNI debe contener solo dígitos.")],)

    class Meta:
        ordering = ["nombre", "id"]

    def __str__(self):
        return self.nombre


class SolicitudCredito(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = "Pendiente"
        APROBADO = "Aprobado"
        RECHAZADO = "Rechazado"
        OBSERVADO = "Observado"

    cliente = models.ForeignKey(Cliente, on_delete=models.PROTECT, related_name="solicitudes")
    monto = models.DecimalField(max_digits=14, decimal_places=2, validators=[MinValueValidator(Decimal("0"))])
    folio = models.CharField(max_length=32, unique=True, null=True, editable=False)
    score = models.PositiveSmallIntegerField(null=True, blank=True)
    estado = models.CharField(max_length=12, choices=Estado.choices, default=Estado.PENDIENTE)
    creada_en = models.DateTimeField(auto_now_add=True)
    fecha_respuesta = models.DateTimeField(null=True, blank=True)
    procesado = models.BooleanField(default=False, db_index=True)
    callback_result = models.JSONField(null=True, blank=True)
    api_retries = models.PositiveIntegerField(default=0)
    evaluando_desde = models.DateTimeField(null=True, blank=True, editable=False)

    class Meta:
        ordering = ["-creada_en", "-id"]
        constraints = [
            models.CheckConstraint(condition=models.Q(monto__gte=0), name="solicitud_monto_no_negativo"),
            models.CheckConstraint(
                condition=models.Q(score__isnull=True) | models.Q(score__lte=100),
                name="solicitud_score_hasta_100",
            ),
        ]

    def __str__(self):
        return self.folio or str(self.pk)
