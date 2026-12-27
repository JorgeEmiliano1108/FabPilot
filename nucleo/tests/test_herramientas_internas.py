"""T-03, T-04 y T-05 (Matriz §6.3): las únicas vías de acción del Asistente de IA.

SA-02 solo lee Paros y el catálogo de su PYME, y solo crea Borradores: nunca aprueba,
editar ni envía nada (LLM06:2025). La PYME sale del token, nunca del cuerpo.
"""
from datetime import timedelta

from django.utils import timezone

from aplicaciones.paros.models import Paro
from tests.claves import ClienteDeServicio


def cliente(pyme_id, cuenta="SA-02", alcance="herramientas:leer"):
    return ClienteDeServicio(cuenta, scope=alcance, pyme=pyme_id)


def crear_paro(pyme, maquina, causa, inicio, registrado_por):
    return Paro.objects.create(
        pyme=pyme, maquina=maquina, inicio=inicio, fin=inicio + timedelta(hours=1),
        tipo="no_planificado", causa=causa, captured_at=inicio, registrado_por=registrado_por,
    )


def test_t03_devuelve_solo_los_paros_de_la_maquina_y_pyme_del_token(pyme_a, pyme_b, maquina_a, maquina_b, crear_usuario):
    ahora = timezone.now()
    tecnico = crear_usuario("R-04", pyme_a)
    ajeno = crear_usuario("R-04", pyme_b, email="tecnico-b@prueba.mx")
    propia = crear_paro(pyme_a, maquina_a, "Ruido en husillo", ahora, tecnico)
    crear_paro(pyme_b, maquina_b, "Ajeno", ahora, ajeno)

    r = cliente(pyme_a.pk, alcance="paros:leer").get("/api/interno/v1/paros/", {"maquina_id": maquina_a.pk})

    assert r.status_code == 200
    # DT-114: la referencia que cita el modelo es «P-<id>», la única que `referencias_verificables` acepta al guardar el Diagnóstico.
    assert [p["id"] for p in r.json()["paros"]] == [f"P-{propia.pk}"]


def test_la_referencia_de_un_paro_entregada_a_c04_es_una_cita_que_c03_verifica(pyme_a, maquina_a, crear_usuario):
    """DT-114: lo que T-03 entrega y lo que C-03 acepta como evidencia son la misma referencia (antes: «1» frente a «P-1»)."""
    from aplicaciones.alertas.evidencia import referencias_verificables
    tecnico = crear_usuario("R-04", pyme_a)
    paro = crear_paro(pyme_a, maquina_a, "Ruido en husillo", timezone.now(), tecnico)
    entregado = cliente(pyme_a.pk, alcance="paros:leer").get("/api/interno/v1/paros/", {"maquina_id": maquina_a.pk}).json()["paros"][0]["id"]
    assert referencias_verificables(pyme_a.pk, maquina_a.pk, [{"referencia": entregado, "tipo": "paro"}])
    assert entregado == f"P-{paro.pk}"
