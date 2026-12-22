import json
import logging
from datetime import timedelta
from decimal import Decimal
from random import random, uniform
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from django.conf import settings
from django.db.models import F, Q
from django.utils import timezone
from .models import SolicitudCredito


logger = logging.getLogger(__name__)
Estado = SolicitudCredito.Estado


def evaluate_credit(monto, dni, random_points):
    riesgo_alto = monto > Decimal("50000")
    penalizacion_monto = int(min(monto / Decimal("5000"), 20))
    puntos = 72 - penalizacion_monto + min(len(dni), 12) + random_points
    if riesgo_alto:
        puntos -= 25

    if sum(int(digito) for digito in dni) % 2 == 0:
        puntos -= 20
    score = max(0, min(100, puntos))

    if len(dni) > 8:
        return score, Estado.APROBADO
    
    if riesgo_alto or score < 50:
        return score, Estado.RECHAZADO
    
    if score >= 75:
        return score, Estado.APROBADO
    
    return score, Estado.OBSERVADO


def claim_attempt(solicitud_id):
    ahora = timezone.now()
    anterior = ahora - timedelta(seconds=45)
    actualizadas = (
        SolicitudCredito.objects.filter(pk=solicitud_id, procesado=False)
        .filter(Q(evaluando_desde__isnull=True) | Q(evaluando_desde__lt=anterior))
        .update(evaluando_desde=ahora)
    )
    return ahora if actualizadas else None


def simulate_evaluation(solicitud):
    ticket = str(solicitud.pk)
    logger.info("Evaluación iniciada para ticket %s", ticket)
    sleep(uniform(6, 10))
    if random() < 0.01:
        logger.warning("Fallo de evaluación simulado para ticket %s", ticket)
        return {
            "ticketId": ticket,
            "score": None,
            "finalStatus": None,
            "message": "La evaluación falló. Puedes volver a intentarlo.",
        }
    score, estado = evaluate_credit(solicitud.monto, solicitud.cliente.dni, int(random() * 21))
    logger.info("Evaluación completada para ticket %s", ticket)
    return {"ticketId": ticket, "score": score, "finalStatus": estado}


def apply_result(solicitud_id, intento, resultado):
    completado = resultado["score"] is not None
    cambios = {
        "fecha_respuesta": timezone.now(),
        "callback_result": resultado,
        "evaluando_desde": None,
    }
    if completado:
        cambios.update(score=resultado["score"], estado=resultado["finalStatus"], procesado=True)
    else:
        cambios.update(api_retries=F("api_retries") + 1)

    return SolicitudCredito.objects.filter(
        pk=solicitud_id, procesado=False, evaluando_desde=intento
    ).update(**cambios)


def allowed_callback(url):
    if not url or url != settings.CREDIT_CALLBACK_URL:
        return False
    parsed = urlsplit(url)
    return parsed.scheme == "https" and bool(parsed.hostname) and not (
        parsed.username or parsed.password or parsed.fragment
    )


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def notify_callback(url, resultado):
    request = Request(
        url,
        data=json.dumps(resultado).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with build_opener(NoRedirect()).open(request, timeout=2):
            return
    except HTTPError as error:
        logger.warning("Callback HTTP %s para ticket %s", error.code, resultado["ticketId"])
    except (URLError, TimeoutError):
        logger.warning("Callback fallido para ticket %s", resultado["ticketId"])
