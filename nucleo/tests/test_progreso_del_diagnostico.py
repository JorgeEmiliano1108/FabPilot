"""F1.2 · C-04 informa etapas reales sobre su propio Diagnóstico En proceso (ADR 0048)."""
from decimal import Decimal

from rest_framework.test import APIClient

from aplicaciones.alertas.models import Alerta, Diagnostico
from tests.claves import token as firmar

URL = "/api/interno/v1/diagnosticos/progreso/"


def cliente(pyme_id, cuenta="SA-02", alcance="diagnosticos:crear"):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {firmar(cuenta, scope=alcance, pyme=pyme_id)}")
    return c


def crear_alerta(pyme, maquina):
    from aplicaciones.notificaciones.models import Notificacion

    alerta = Alerta.objects.create(pyme=pyme, maquina=maquina, puntaje=Decimal("0.85"), umbral=Decimal("0.70"))
    Diagnostico.objects.create(pyme=pyme, alerta=alerta, estado="en_proceso", etapa="leyendo_datos")
    return alerta


def test_sa02_actualiza_la_etapa_y_la_traza_del_diagnostico_en_proceso(pyme_a, maquina_a):
    alerta = crear_alerta(pyme_a, maquina_a)
    r = cliente(pyme_a.pk).post(URL, {
        "alerta_id": alerta.pk, "maquina_id": maquina_a.pk, "traza_id": "t" * 32, "etapa": "redactando",
    }, format="json")

    assert r.status_code == 200, r.content
    diagnostico = Diagnostico.objects.de(pyme_a).get(alerta=alerta)
    assert diagnostico.estado == "en_proceso"
    assert diagnostico.etapa == "redactando"
    assert diagnostico.traza_id == "t" * 32


def test_un_resultado_final_no_puede_volver_a_en_proceso(pyme_a, maquina_a):
    alerta = crear_alerta(pyme_a, maquina_a)
    agente = APIClient()
    agente.credentials(HTTP_AUTHORIZATION=f"Bearer {firmar('SA-02', scope='diagnosticos:crear', pyme=pyme_a.pk)}")
    assert agente.post("/api/interno/v1/diagnosticos/", {
        "alerta_id": alerta.pk, "maquina_id": maquina_a.pk, "estado": "completo", "traza_id": "t" * 32,
    }, format="json").status_code == 201

    r = cliente(pyme_a.pk).post(URL, {
        "alerta_id": alerta.pk, "maquina_id": maquina_a.pk, "traza_id": "t" * 32, "etapa": "redactando",
    }, format="json")

    assert r.status_code == 409
    diagnostico = Diagnostico.objects.de(pyme_a).get(alerta=alerta)
    assert diagnostico.estado == "completo" and diagnostico.etapa == ""


def test_cuenta_alcance_pyme_maquina_y_traza_se_verifican(pyme_a, pyme_b, maquina_a, maquina_b):
    alerta = crear_alerta(pyme_a, maquina_a)
    base = {"alerta_id": alerta.pk, "maquina_id": maquina_a.pk, "traza_id": "t" * 32, "etapa": "redactando"}

    assert cliente(pyme_a.pk, cuenta="SA-01").post(URL, base, format="json").status_code in (401, 403)
    assert cliente(pyme_a.pk, alcance="alertas:crear").post(URL, base, format="json").status_code == 403
    assert cliente(pyme_b.pk).post(URL, base, format="json").status_code == 404
    assert cliente(pyme_a.pk).post(URL, {**base, "maquina_id": maquina_b.pk}, format="json").status_code == 422

    cliente(pyme_a.pk).post(URL, {**base, "traza_id": "t" * 32}, format="json")
    assert cliente(pyme_a.pk).post(URL, {**base, "traza_id": "x" * 32}, format="json").status_code == 422
    assert Diagnostico.objects.de(pyme_a).get(alerta=alerta).etapa == "redactando"
