"""ADR 0052: la pregunta real llega al Asistente, el Diagnóstico viaja como contexto y cada
usuario solo ve su Conversación."""
from decimal import Decimal

import pytest

from aplicaciones.alertas.models import Alerta, Diagnostico, Evidencia
from aplicaciones.conversaciones import servicio
from aplicaciones.conversaciones.models import Conversacion, MensajeDeConversacion

URL = "/api/v1/conversaciones/"


@pytest.fixture(autouse=True)
def habilitada(settings, monkeypatch):
    settings.CONVERSACION_HABILITADA = True
    monkeypatch.setattr(servicio, "lanzar", lambda fn: None)


@pytest.fixture
def alerta(pyme_a, maquina_a):
    return Alerta.objects.create(pyme=pyme_a, maquina=maquina_a,
                                 puntaje=Decimal("0.85"), umbral=maquina_a.umbral)


@pytest.fixture
def diagnostico(pyme_a, alerta):
    d = Diagnostico.objects.create(pyme=pyme_a, alerta=alerta, estado="completo",
                                   causa_probable="Desgaste del rodamiento", traza_id="traza-d")
    Evidencia.objects.create(pyme=pyme_a, diagnostico=d, tipo="lectura", referencia="L-20481",
                             resumen="Vibración alta", fecha="2026-12-01T10:00:00Z")
    return d


def responder_que(vistos):
    def responder(contexto, traza_id):
        vistos.append(contexto)
        return {"estado": "completo", "respuesta": "Por el rodamiento.", "citas": [], "traza_id": "t"}
    return responder


def crear(cliente, alerta, pregunta="¿Por qué se diagnosticó esto?"):
    return cliente.post(URL, {"contexto_tipo": "alerta", "contexto_id": alerta.pk, "pregunta": pregunta},
                        format="json")


def test_la_pregunta_real_llega_al_asistente(cliente_de, crear_usuario, pyme_a, alerta, diagnostico):
    vistos = []
    cliente = cliente_de(crear_usuario("R-04", pyme_a))
    r = crear(cliente, alerta)
    mensaje = MensajeDeConversacion.objects.de(pyme_a).get(pk=r.json()["mensaje_id"])

    servicio.procesar_mensaje(mensaje, "¿Por qué se diagnosticó esto?", responder=responder_que(vistos))

    assert vistos[0]["pregunta"] == "¿Por qué se diagnosticó esto?"


def test_el_contexto_lleva_el_diagnostico_y_su_evidencia(cliente_de, crear_usuario, pyme_a, alerta, diagnostico):
    vistos = []
    cliente = cliente_de(crear_usuario("R-04", pyme_a))
    mensaje = MensajeDeConversacion.objects.de(pyme_a).get(pk=crear(cliente, alerta).json()["mensaje_id"])

    servicio.procesar_mensaje(mensaje, "¿por qué?", responder=responder_que(vistos))

    contexto = vistos[0]["diagnostico"]
    assert contexto["id"] == diagnostico.pk
    assert contexto["causa"] == "Desgaste del rodamiento"
    assert contexto["estado"] == "completo"
    assert contexto["evidencia"][0]["referencia"] == "L-20481"
    assert contexto["evidencia"][0]["resumen"] == "Vibración alta"


def test_un_contexto_de_otra_pyme_es_404_y_no_deja_mensajes(cliente_de, crear_usuario, pyme_a, pyme_b, maquina_b):
    alerta_ajena = Alerta.objects.create(pyme=pyme_b, maquina=maquina_b,
                                         puntaje=Decimal("0.9"), umbral=maquina_b.umbral)
    cliente = cliente_de(crear_usuario("R-01", pyme_a))

    r = crear(cliente, alerta_ajena)

    assert r.status_code == 404
    assert not Conversacion.objects.de(pyme_a).exists()
    assert not MensajeDeConversacion.objects.de(pyme_a).exists()


def test_otro_usuario_de_la_misma_pyme_no_ve_la_conversacion(cliente_de, crear_usuario, pyme_a, alerta):
    autor = cliente_de(crear_usuario("R-04", pyme_a, email="autor@prueba.mx"))
    otro = cliente_de(crear_usuario("R-04", pyme_a, email="otro@prueba.mx"))
    conversacion_id = crear(autor, alerta).json()["id"]

    assert otro.get(f"{URL}{conversacion_id}/").status_code == 404
    assert otro.post(f"{URL}{conversacion_id}/mensajes/",
                     {"contexto_tipo": "alerta", "contexto_id": alerta.pk, "pregunta": "otra"},
                     format="json").status_code == 404


def test_continuar_respeta_el_interruptor(cliente_de, crear_usuario, pyme_a, alerta, settings):
    cliente = cliente_de(crear_usuario("R-01", pyme_a))
    conversacion_id = crear(cliente, alerta).json()["id"]
    settings.CONVERSACION_HABILITADA = False

    r = cliente.post(f"{URL}{conversacion_id}/mensajes/",
                     {"contexto_tipo": "alerta", "contexto_id": alerta.pk, "pregunta": "otra"}, format="json")

    assert r.status_code == 503


def test_continuar_respeta_la_cuota(cliente_de, crear_usuario, pyme_a, alerta):
    from django.core.cache import cache

    usuario = crear_usuario("R-01", pyme_a)
    cliente = cliente_de(usuario)
    conversacion_id = crear(cliente, alerta).json()["id"]
    cache.set(f"conversacion:{usuario.pk}", 20, 3600)

    r = cliente.post(f"{URL}{conversacion_id}/mensajes/",
                     {"contexto_tipo": "alerta", "contexto_id": alerta.pk, "pregunta": "otra"}, format="json")

    assert r.status_code == 429


def test_la_conversacion_no_pasa_de_diez_turnos(cliente_de, crear_usuario, pyme_a, alerta):
    cliente = cliente_de(crear_usuario("R-01", pyme_a))
    conversacion_id = crear(cliente, alerta).json()["id"]
    conversacion = Conversacion.objects.de(pyme_a).get(pk=conversacion_id)
    for i in range(10):
        MensajeDeConversacion.objects.create(pyme=pyme_a, conversacion=conversacion, rol="persona",
                                             contenido=f"pregunta {i}", estado="completo")

    r = cliente.post(f"{URL}{conversacion_id}/mensajes/",
                     {"contexto_tipo": "alerta", "contexto_id": alerta.pk, "pregunta": "una más"}, format="json")

    assert r.status_code == 429
