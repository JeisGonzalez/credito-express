from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import Cliente, SolicitudCredito
from .serializers import ClienteSerializer, CrearSolicitudSerializer, EvaluacionSerializer, FalloEvaluacionSerializer, MensajeSerializer, ResultadoSerializer, SolicitudSerializer
from .services import allowed_callback, apply_result, claim_attempt, notify_callback, simulate_evaluation


@extend_schema(responses={200: {"type": "object", "properties": {"status": {"type": "string"}}}})
@api_view(["GET"])
def health(request):
    return Response({"status": "ok"})


@extend_schema_view(
    get=extend_schema(responses=ClienteSerializer(many=True)),
    post=extend_schema(request=ClienteSerializer, responses={201: ClienteSerializer}),
)
@api_view(["GET", "POST"])
def clients(request):
    if request.method == "GET":
        return Response(ClienteSerializer(Cliente.objects.all(), many=True).data)
    serializer = ClienteSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(serializer.data, status=status.HTTP_201_CREATED)


@extend_schema_view(
    get=extend_schema(
        parameters=[OpenApiParameter("processed", bool, description="Filtra por solicitudes procesadas.")],
        responses=SolicitudSerializer(many=True),
    ),
    post=extend_schema(request=CrearSolicitudSerializer, responses={201: SolicitudSerializer}),
)
@api_view(["GET", "POST"])
def requests_view(request):
    if request.method == "GET":
        solicitudes = SolicitudCredito.objects.select_related("cliente")
        processed = request.query_params.get("processed")
        if processed is not None:
            if processed not in {"true", "false"}:
                return Response({"message": "processed debe ser true o false."}, status=400)
            solicitudes = solicitudes.filter(procesado=processed == "true")
        return Response(SolicitudSerializer(solicitudes, many=True).data)

    serializer = CrearSolicitudSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    with transaction.atomic():
        solicitud = serializer.save()
        year = timezone.localtime(solicitud.creada_en).year
        solicitud.folio = f"CR-{year}-{solicitud.pk:03d}"
        solicitud.save(update_fields=["folio"])
    return Response(SolicitudSerializer(solicitud).data, status=status.HTTP_201_CREATED)


@extend_schema(
    request=EvaluacionSerializer,
    responses={
        200: ResultadoSerializer,
        400: {"description": "Datos inválidos o distintos de los registrados."},
        404: {"description": "Solicitud inexistente."},
        409: MensajeSerializer,
        500: FalloEvaluacionSerializer,
    },
)
@api_view(["POST"])
def process_credit(request):
    serializer = EvaluacionSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    datos = serializer.validated_data
    callback = datos.get("callbackUrl")
    if callback and not allowed_callback(callback):
        return Response({"message": "callbackUrl no está configurada para esta API."}, status=400)

    solicitud = get_object_or_404(
        SolicitudCredito.objects.select_related("cliente"), pk=int(datos["ticketId"])
    )
    if datos["dni"] != solicitud.cliente.dni or datos["monto"] != solicitud.monto:
        return Response({"message": "El DNI o monto no coincide con la solicitud."}, status=400)
    if solicitud.procesado:
        return Response(solicitud.callback_result)

    intento = claim_attempt(solicitud.pk)
    if intento is None:
        return Response({"message": "La solicitud se está evaluando. Actualiza la lista."}, status=409)

    resultado = simulate_evaluation(solicitud)
    if not apply_result(solicitud.pk, intento, resultado):
        return Response({"message": "El intento ya no está activo. Actualiza la lista."}, status=409)
    if callback:
        notify_callback(callback, resultado)
    return Response(resultado, status=500 if resultado["score"] is None else 200)
