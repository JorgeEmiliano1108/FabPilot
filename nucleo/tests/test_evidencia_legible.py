"""RF-07 / S11: la Evidencia se muestra como resumen legible sin perder el ID por trazabilidad."""
from datetime import timedelta
from decimal import Decimal

from django.utils import timezone
from rest_framework.test import APIClient

from aplicaciones.alertas.evidencia import detalles_para
from aplicaciones.alertas.models import Alerta
from aplicaciones.paros.models import Paro
from tests.claves import token as firmar


def _alerta(pyme, maquina):
    return Alerta.objects.create(pyme=pyme, maquina=maquina, puntaje=Decimal("0.82"), umbral=Decimal("0.70"))


def _persistir(pyme_id, alerta, maquina_id, evidencia):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {firmar('SA-02', scope='diagnosticos:crear', pyme=pyme_id)}")
    r = c.post("/api/interno/v1/diagnosticos/", {
        "alerta_id": alerta.pk, "maquina_id": maquina_id, "estado": "completo",
        "causa_probable": "Desgaste del rodamiento", "traza_id": "t" * 32, "evidencia": evidencia,
    }, format="json")
    assert r.status_code == 201, r.content


def test_la_api_devuelve_resumen_y_fecha_y_conserva_los_ids(cliente_de, crear_usuario, pyme_a, maquina_a):
    alerta = _alerta(pyme_a, maquina_a)
    inicio = timezone.now() - timedelta(hours=1)
    paro = Paro.objects.create(
        pyme=pyme_a, maquina=maquina_a, inicio=inicio, fin=inicio + timedelta(minutes=30),
        tipo="no_planificado", causa="Ruido en husillo", captured_at=inicio, registrado_por=crear_usuario("R-04", pyme_a),
    )
    _persistir(pyme_a.pk, alerta, maquina_a.pk, [
        {"referencia": "L-20481", "tipo": "lectura", "resumen": "Temperatura 82 °C", "fecha": "2026-11-30T10:00:00"},
        {"referencia": f"P-{paro.pk}", "tipo": "paro", "resumen": "Ruido en husillo", "fecha": inicio.isoformat()},
    ])

    r = cliente_de(crear_usuario("R-04", pyme_a, email="lector@prueba.mx")).get("/api/v1/alertas/")

    assert r.status_code == 200
    diagnostico = next(x for x in r.json()["results"] if x["id"] == alerta.pk)["diagnostico"]
    assert diagnostico["evidencia"] == ["L-20481", f"P-{paro.pk}"]
    assert diagnostico["evidencia_detalle"] == [
        {"referencia": "L-20481", "tipo": "lectura", "resumen": "Temperatura 82 °C", "fecha": "2026-11-30T10:00:00",
         "fuente": "", "pagina": None},
        {"referencia": f"P-{paro.pk}", "tipo": "paro", "resumen": "Ruido en husillo", "fecha": inicio.isoformat(),
         "fuente": "", "pagina": None},
    ]


def test_el_detalle_cuesta_una_sola_consulta(django_assert_num_queries, crear_usuario, pyme_a, maquina_a):
    alerta = _alerta(pyme_a, maquina_a)
    _persistir(pyme_a.pk, alerta, maquina_a.pk, [
        {"referencia": "L-1", "tipo": "lectura", "resumen": "A"},
        {"referencia": "L-2", "tipo": "lectura", "resumen": "B"},
    ])
    diagnostico = Alerta.objects.de(pyme_a).get(pk=alerta.pk).diagnostico

    with django_assert_num_queries(1):
        detalles = detalles_para(diagnostico)

    assert [d["resumen"] for d in detalles] == ["A", "B"]
