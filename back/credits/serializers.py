from decimal import Decimal
from rest_framework import serializers
from rest_framework.validators import UniqueValidator
from .models import Cliente, SolicitudCredito


class DniField(serializers.RegexField):
    def __init__(self, **kwargs):
        super().__init__(
            r"\A[0-9]+\Z",
            max_length=30,
            trim_whitespace=False,
            error_messages={"invalid": "El DNI debe contener solo dígitos."},
            **kwargs,
        )

    def to_internal_value(self, data):
        if not isinstance(data, str):
            raise serializers.ValidationError("El DNI debe enviarse como texto.")
        return super().to_internal_value(data)


class ClienteSerializer(serializers.ModelSerializer):
    dni = DniField(validators=[
        UniqueValidator(queryset=Cliente.objects.all(), message="Ya existe un cliente con ese DNI."),
    ])

    class Meta:
        model = Cliente
        fields = ("id", "nombre", "dni")


class CrearSolicitudSerializer(serializers.ModelSerializer):
    class Meta:
        model = SolicitudCredito
        fields = ("cliente", "monto")


class SolicitudSerializer(serializers.ModelSerializer):
    cliente = ClienteSerializer(read_only=True)

    class Meta:
        model = SolicitudCredito
        fields = (
            "id", "cliente", "monto", "folio", "score", "estado", "creada_en",
            "fecha_respuesta", "procesado", "callback_result", "api_retries",
        )


class EvaluacionSerializer(serializers.Serializer):
    ticketId = serializers.RegexField(r"\A[1-9][0-9]{0,18}\Z")
    dni = DniField()
    monto = serializers.DecimalField(max_digits=14, decimal_places=2, min_value=Decimal("0"))
    callbackUrl = serializers.URLField(required=False, max_length=2048)

    def validate_ticketId(self, value):
        if int(value) > 2**63 - 1:
            raise serializers.ValidationError("El ticketId no es válido.")
        return value


class ResultadoSerializer(serializers.Serializer):
    ticketId = serializers.CharField()
    score = serializers.IntegerField(min_value=0, max_value=100)
    finalStatus = serializers.ChoiceField(
        choices=[
            SolicitudCredito.Estado.APROBADO,
            SolicitudCredito.Estado.RECHAZADO,
            SolicitudCredito.Estado.OBSERVADO,
        ],
    )


class MensajeSerializer(serializers.Serializer):
    message = serializers.CharField()


class FalloEvaluacionSerializer(MensajeSerializer):
    ticketId = serializers.CharField()
    score = serializers.IntegerField(allow_null=True)
    finalStatus = serializers.CharField(allow_null=True)
