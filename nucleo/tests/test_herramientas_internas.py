"""T-03, T-04 y T-05 (Matriz §6.3): las únicas vías de acción del Asistente de IA.

SA-02 solo lee Paros y el catálogo de su PYME, y solo crea Borradores: nunca aprueba,
editar ni envía nada (LLM06:2025). La PYME sale del token, nunca del cuerpo.
"""
from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from aplicaciones.alertas.models import Alerta
from aplicaciones.bitacora.models import Entrada
from aplicaciones.componentes.models import Repuesto
from aplicaciones.ordenes.models import Borrador
from aplicaciones.paros.models import Paro
from tests.claves import ClienteDeServicio, token as firmar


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


def test_t04_encuentra_repuesto_por_palabras_de_una_frase(crear_usuario, pyme_a):
    """El grafo envía la causa probable como frase, no como nombre exacto."""
    from aplicaciones.componentes.models import Repuesto
    Repuesto.objects.create(pyme=pyme_a, nombre="Rodamiento 6205-2RS", precio=Decimal("1250.00"), activo=True)
    c = APIClient()
    tk = firmar("SA-02", scope="catalogo:leer", pyme=pyme_a.pk)
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {tk}")
    r = c.get("/api/interno/v1/repuestos/", {"texto": "Desgaste del rodamiento del husillo"})
    assert r.status_code == 200
    assert [x["nombre"] for x in r.json()["repuestos"]] == ["Rodamiento 6205-2RS"]


def test_t04_devuelve_solo_repuestos_activos_de_la_pyme(pyme_a, pyme_b):
    propio = Repuesto.objects.create(pyme=pyme_a, nombre="Rodamiento 6205", precio=Decimal("1250.00"))
    Repuesto.objects.create(pyme=pyme_a, nombre="Filtro viejo", precio=Decimal("100.00"), activo=False)
    Repuesto.objects.create(pyme=pyme_b, nombre="Ajeno", precio=Decimal("10.00"))

    r = cliente(pyme_a.pk, alcance="catalogo:leer").get("/api/interno/v1/repuestos/", {"texto": "Rodamiento"})

    assert r.status_code == 200
    assert [x["id"] for x in r.json()["repuestos"]] == [propio.pk]


@pytest.fixture
def alerta_de(pyme_a, maquina_a):
    return Alerta.objects.create(pyme=pyme_a, maquina=maquina_a, puntaje=Decimal("0.82"), umbral=Decimal("0.70"))


def test_t05_crea_borrador_dentro_del_limite(pyme_a, alerta_de):
    repuesto = Repuesto.objects.create(pyme=pyme_a, nombre="Rodamiento 6205", precio=Decimal("1250.00"))
    r = cliente(pyme_a.pk, alcance="borradores:crear").post("/api/interno/v1/borradores/", {
        "alerta_id": alerta_de.pk, "repuesto_id": repuesto.pk, "cantidad": 2, "traza_id": "t" * 32,
    }, format="json")

    assert r.status_code == 201, r.content
    borrador = Borrador.objects.de(pyme_a).get()
    assert borrador.monto == Decimal("2500.00")
    assert borrador.alerta == alerta_de and borrador.repuesto == repuesto
    assert borrador.estado == "pendiente"


def test_t05_monto_sobre_el_limite_no_crea_borrador_y_aviso(pyme_a, alerta_de):
    Repuesto.objects.create(pyme=pyme_a, nombre="Motor completo", precio=Decimal("25000.00"))
    repuesto = Repuesto.objects.de(pyme_a).get()
    r = cliente(pyme_a.pk, alcance="borradores:crear").post("/api/interno/v1/borradores/", {
        "alerta_id": alerta_de.pk, "repuesto_id": repuesto.pk, "cantidad": 1,
    }, format="json")

    assert r.status_code == 422
    assert "detail" in r.json()
    assert not Borrador.objects.de(pyme_a).exists()


def test_t05_repuesto_de_otra_pyme_es_404(pyme_a, pyme_b, alerta_de):
    ajeno = Repuesto.objects.create(pyme=pyme_b, nombre="Ajeno", precio=Decimal("10.00"))
    r = cliente(pyme_a.pk, alcance="borradores:crear").post("/api/interno/v1/borradores/", {
        "alerta_id": alerta_de.pk, "repuesto_id": ajeno.pk, "cantidad": 1,
    }, format="json")
    assert r.status_code == 404


def test_t05_un_solo_borrador_por_alerta(pyme_a, alerta_de):
    repuesto = Repuesto.objects.create(pyme=pyme_a, nombre="Rodamiento", precio=Decimal("100.00"))
    api = cliente(pyme_a.pk, alcance="borradores:crear")
    cuerpo = {"alerta_id": alerta_de.pk, "repuesto_id": repuesto.pk, "cantidad": 1}
    assert api.post("/api/interno/v1/borradores/", cuerpo, format="json").status_code == 201
    assert api.post("/api/interno/v1/borradores/", cuerpo, format="json").status_code == 409


def test_t05_deja_entrada_de_agente_en_la_bitacora(pyme_a, alerta_de):
    repuesto = Repuesto.objects.create(pyme=pyme_a, nombre="Rodamiento", precio=Decimal("100.00"))
    cliente(pyme_a.pk, alcance="borradores:crear").post("/api/interno/v1/borradores/", {
        "alerta_id": alerta_de.pk, "repuesto_id": repuesto.pk, "cantidad": 1, "traza_id": "z" * 32,
    }, format="json")

    entrada = Entrada.objects.de(pyme_a).get()
    assert entrada.actor_tipo == "agente"
    assert entrada.cuenta_servicio == "SA-02"
    assert entrada.traza_id == "z" * 32
    assert entrada.referencia.startswith("borrador:")


def test_la_referencia_de_un_paro_entregada_a_c04_es_una_cita_que_c03_verifica(pyme_a, maquina_a, crear_usuario):
    """DT-114: lo que T-03 entrega y lo que C-03 acepta como evidencia son la misma referencia (antes: «1» frente a «P-1»)."""
    from aplicaciones.alertas.evidencia import referencias_verificables
    tecnico = crear_usuario("R-04", pyme_a)
    paro = crear_paro(pyme_a, maquina_a, "Ruido en husillo", timezone.now(), tecnico)
    entregado = cliente(pyme_a.pk, alcance="paros:leer").get("/api/interno/v1/paros/", {"maquina_id": maquina_a.pk}).json()["paros"][0]["id"]
    assert referencias_verificables(pyme_a.pk, maquina_a.pk, [{"referencia": entregado, "tipo": "paro"}])
    assert entregado == f"P-{paro.pk}"
