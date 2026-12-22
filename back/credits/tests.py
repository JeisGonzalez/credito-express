from decimal import Decimal
from unittest.mock import patch
from django.test import override_settings
from rest_framework.test import APITestCase
from .models import SolicitudCredito
from .services import evaluate_credit


class CreditFlowTests(APITestCase):
    def setUp(self):
        cliente = self.client.post(
            "/api/clients/", {"nombre": "Ana Demo", "dni": "012345678"}, format="json",
        )
        self.assertEqual(cliente.status_code, 201)
        self.assertEqual(cliente.data["dni"], "012345678")
        self.cliente_id = cliente.data["id"]

    def registrar(self):
        response = self.client.post(
            "/api/requests/", {"cliente": self.cliente_id, "monto": 20000}, format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertRegex(response.data["folio"], r"^CR-\d{4}-\d{3,}$")
        return str(response.data["id"])

    def evaluar(self, ticket, **datos):
        body = {"ticketId": ticket, "dni": "012345678", "monto": 20000, **datos}
        return self.client.post("/api/credit/process", body, format="json")

    @override_settings(CREDIT_CALLBACK_URL="https://notificacion.example/resultado")
    @patch("credits.views.notify_callback")
    @patch("credits.services.sleep")
    @patch("credits.services.random", side_effect=[0.5, 0.5])
    def test_success_saves_result_and_removes_pending(self, _, pause, callback):
        ticket = self.registrar()
        self.assertEqual(len(self.client.get("/api/requests/?processed=false").data), 1)

        url = "https://notificacion.example/resultado"
        evaluated = self.evaluar(ticket, callbackUrl=url)
        self.assertEqual(evaluated.status_code, 200)
        self.assertEqual(evaluated.data["ticketId"], ticket)
        self.assertEqual(evaluated.data["finalStatus"], "Aprobado")
        self.assertTrue(6 <= pause.call_args.args[0] <= 10)
        callback.assert_called_once_with(url, evaluated.data)

        row = SolicitudCredito.objects.get(pk=ticket)
        self.assertTrue(row.procesado)
        self.assertEqual(row.callback_result, evaluated.data)
        self.assertIsNotNone(row.fecha_respuesta)
        self.assertEqual(self.client.get("/api/requests/?processed=false").data, [])
        repeated = self.evaluar(ticket)
        self.assertEqual(repeated.data, evaluated.data)
        pause.assert_called_once()

    @patch("credits.services.sleep")
    @patch("credits.services.random", return_value=0)
    def test_failure_stays_pending_and_counts_attempt(self, _, pause):
        ticket = self.registrar()
        response = self.evaluar(ticket)
        self.assertEqual(response.status_code, 500)
        self.assertIsNone(response.data["score"])
        rows = self.client.get("/api/requests/?processed=false").data
        self.assertEqual(rows[0]["api_retries"], 1)
        self.assertEqual(rows[0]["estado"], "Pendiente")
        self.assertEqual(rows[0]["callback_result"]["ticketId"], ticket)
        pause.assert_called_once()

    def test_invalid_fields_and_unregistered_callback_are_rejected(self):
        ticket = self.registrar()
        for dni in ("123A", " 012345678", "012345678 ", "012-345678", 12345678):
            with self.subTest(dni=dni):
                cliente = self.client.post(
                    "/api/clients/", {"nombre": "Otro", "dni": dni}, format="json",
                )
                self.assertEqual(cliente.status_code, 400)
                self.assertIn("dni", cliente.data)
                evaluacion = self.evaluar(ticket, dni=dni)
                self.assertEqual(evaluacion.status_code, 400)
                self.assertIn("dni", evaluacion.data)
        duplicado = self.client.post(
            "/api/clients/", {"nombre": "Otro", "dni": "012345678"}, format="json",
        )
        self.assertEqual(duplicado.status_code, 400)
        self.assertIn("dni", duplicado.data)
        self.assertEqual(self.evaluar(ticket, monto=-1).status_code, 400)
        self.assertEqual(self.evaluar(ticket, monto=21000).status_code, 400)
        self.assertEqual(self.evaluar(ticket, callbackUrl="https://otro.example/").status_code, 400)
        self.assertEqual(self.evaluar("99999").status_code, 404)
        self.assertEqual(self.client.post(
            "/api/requests/", {"cliente": self.cliente_id, "monto": -1}, format="json",
        ).status_code, 400)

    def test_risk_rules_apply_in_documented_order(self):
        base, decision = evaluate_credit(Decimal("10000"), "11111112", 0)
        penalizado, observado = evaluate_credit(Decimal("10000"), "11111111", 0)
        self.assertEqual(base - penalizado, 20)
        self.assertEqual(decision, "Aprobado")
        self.assertEqual(observado, "Observado")
        self.assertEqual(evaluate_credit(Decimal("50001"), "11111112", 0)[1], "Rechazado")
        self.assertEqual(evaluate_credit(Decimal("50001"), "011111112", 0)[1], "Aprobado")
