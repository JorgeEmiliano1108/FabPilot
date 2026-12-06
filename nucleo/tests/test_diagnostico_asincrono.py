"""F1 · El Diagnóstico nace En proceso con la Alerta y termina en segundo plano (ADR 0048)."""
from datetime import timedelta
from decimal import Decimal

from django.core.management import call_command
from django.utils import timezone
from rest_framework.test import APIClient

from aplicaciones.alertas.models import Alerta, Diagnostico, Evidencia
from tests.claves import token as firmar

URL = "/api/interno/v1/alertas/"


def cliente(pyme_id):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {firmar('SA-03', scope='alertas:crear', pyme=pyme_id)}")
    return c


def test_la_alerta_nace_con_un_diagnostico_en_proceso(pyme_a, maquina_a):
    r = cliente(pyme_a.pk).post(URL, {"maquina_id": maquina_a.pk, "puntaje": 0.85}, format="json")

    assert r.status_code == 201, r.content
    alerta = Alerta.objects.de(pyme_a).get(pk=r.json()["id"])
    diagnostico = Diagnostico.objects.de(pyme_a).get(alerta=alerta)
    assert diagnostico.estado == "en_proceso"
    assert diagnostico.etapa == "leyendo_datos"
    assert diagnostico.traza_id == ""


def test_el_resultado_final_reemplaza_al_placeholder_y_el_primero_gana(pyme_a, maquina_a):
    alerta_id = cliente(pyme_a.pk).post(URL, {"maquina_id": maquina_a.pk, "puntaje": 0.85}, format="json").json()["id"]
    agente = APIClient()
    agente.credentials(HTTP_AUTHORIZATION=f"Bearer {firmar('SA-02', scope='diagnosticos:crear', pyme=pyme_a.pk)}")
    cuerpo = {
        "alerta_id": alerta_id, "maquina_id": maquina_a.pk, "estado": "completo",
        "causa_probable": "Rodamiento desgastado", "traza_id": "t" * 32,
        "evidencia": [{"referencia": "L-20481", "tipo": "lectura", "resumen": "Temperatura 82 °C"}],
    }

    assert agente.post("/api/interno/v1/diagnosticos/", cuerpo, format="json").status_code == 201
    assert agente.post("/api/interno/v1/diagnosticos/", {
        **cuerpo, "estado": "incompleto", "causa_probable": "Otra causa", "traza_id": "x" * 32,
    }, format="json").status_code == 200

    diagnostico = Diagnostico.objects.de(pyme_a).get(alerta_id=alerta_id)
    assert diagnostico.estado == "completo"
    assert diagnostico.causa_probable == "Rodamiento desgastado"
    assert diagnostico.traza_id == "t" * 32
    assert diagnostico.etapa == ""
    assert Evidencia.objects.de(pyme_a).filter(diagnostico=diagnostico).count() == 1


def test_el_watchdog_cierra_un_diagnostico_estancado(pyme_a, maquina_a):
    from aplicaciones.alertas.models import Alerta

    cliente(pyme_a.pk).post(URL, {"maquina_id": maquina_a.pk, "puntaje": 0.85}, format="json")
    vieja = Alerta.objects.de(pyme_a).get().diagnostico
    Diagnostico.objects.sin_filtro_de_pyme().filter(pk=vieja.pk).update(creado_en=timezone.now() - timedelta(seconds=91))

    call_command("marcar_diagnosticos_estancados")

    vieja.refresh_from_db()
    assert vieja.estado == "incompleto" and vieja.etapa == ""


def test_la_app_ve_la_etapa_del_diagnostico_en_proceso(pyme_a, maquina_a, crear_usuario):
    from aplicaciones.alertas.models import Alerta

    alerta_id = cliente(pyme_a.pk).post(URL, {"maquina_id": maquina_a.pk, "puntaje": 0.85}, format="json").json()["id"]
    usuario = APIClient()
    usuario.force_authenticate(crear_usuario("R-01", pyme_a))

    r = usuario.get("/api/v1/alertas/")

    assert r.status_code == 200
    diagnostico = next(a for a in r.json()["results"] if a["id"] == alerta_id)["diagnostico"]
    assert diagnostico["estado"] == "en_proceso"
    assert diagnostico["etapa"] == "leyendo_datos"
