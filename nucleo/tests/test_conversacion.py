"""S5 - Conversaciones en C-03: 202, persistencia, PYME aislada y limite de ritmo."""
from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework import status

from aplicaciones.alertas.models import Alerta
from aplicaciones.conversaciones import servicio
from aplicaciones.conversaciones.models import Conversacion, MensajeDeConversacion

URL = "/api/v1/conversaciones/"


@pytest.fixture(autouse=True)
def sin_hilo(monkeypatch, settings):
    settings.CONVERSACION_HABILITADA = True
    monkeypatch.setattr(servicio, "lanzar", lambda fn: None)
RESPUESTA = {
    "estado": "completo",
    "respuesta": "Cambia el aceite cada 500 horas.",
    "citas": [{"referencia": "M-11#p14", "tipo": "manual", "fuente": "Manual VF-2", "pagina": 14}],
    "traza_id": "traza-s5",
}


@pytest.fixture
def alerta(pyme_a, maquina_a):
    maquina_a.marca, maquina_a.modelo = "Haas", "VF-2"
    maquina_a.save()
    return Alerta.objects.create(pyme=pyme_a, maquina=maquina_a,
                                 puntaje=Decimal("0.85"), umbral=maquina_a.umbral)


def falso_responder(contexto, traza_id):
    return RESPUESTA


def test_conversacion_deshabilitada_es_503_en_problem_json(cliente_de, crear_usuario, pyme_a, alerta, settings):
    settings.CONVERSACION_HABILITADA = False
    r = cliente_de(crear_usuario("R-04", pyme_a)).post(
        URL, {"contexto_tipo": "alerta", "contexto_id": alerta.pk, "pregunta": "aceite"}, format="json")
    assert r.status_code == 503
    assert r["Content-Type"].startswith("application/problem+json"), r["Content-Type"]


def test_continuar_con_otro_contexto_es_400_en_problem_json(cliente_de, crear_usuario, pyme_a, alerta, monkeypatch):
    monkeypatch.setattr(servicio, "_responder_por_http", falso_responder)
    cliente = cliente_de(crear_usuario("R-04", pyme_a))
    creada = cliente.post(URL, {"contexto_tipo": "alerta", "contexto_id": alerta.pk, "pregunta": "aceite"},
                          format="json").json()
    r = cliente.post(f"{URL}{creada['id']}/mensajes/",
                     {"contexto_tipo": "alerta", "contexto_id": alerta.pk + 1, "pregunta": "otra"}, format="json")
    assert r.status_code == 400
    assert r["Content-Type"].startswith("application/problem+json"), r["Content-Type"]


def test_r01_encola_y_el_servicio_guarda_la_respuesta(cliente_de, crear_usuario, pyme_a, alerta, monkeypatch):
    monkeypatch.setattr(servicio, "_responder_por_http", falso_responder)
    cliente = cliente_de(crear_usuario("R-04", pyme_a))
    r = cliente.post(URL, {"contexto_tipo": "alerta", "contexto_id": alerta.pk,
                           "pregunta": "¿cada cuánto cambiar el aceite?"}, format="json")
    assert r.status_code == status.HTTP_202_ACCEPTED, r.content
    datos = r.json()
    assert datos["estado"] == "en_proceso"

    conversacion = Conversacion.objects.de(pyme_a).get(pk=datos["id"])
    mensaje = MensajeDeConversacion.objects.de(pyme_a).get(pk=datos["mensaje_id"])
    servicio.procesar_mensaje(mensaje, "¿cada cuánto cambiar el aceite?", responder=falso_responder)
    mensaje.refresh_from_db()
    conversacion.refresh_from_db()

    assert mensaje.estado == "completo" and mensaje.citas[0]["referencia"] == "M-11#p14"
    assert conversacion.estado == "completo" and conversacion.traza_id == "traza-s5"
    assert cliente.get(f"{URL}{conversacion.pk}/").json()[-1]["contenido"] == RESPUESTA["respuesta"]


def test_r04_puede_conversar_y_r05_no(cliente_de, crear_usuario, pyme_a, alerta):
    tecnico = cliente_de(crear_usuario("R-04", pyme_a))
    assert tecnico.post(URL, {"contexto_tipo": "alerta", "contexto_id": alerta.pk,
                              "pregunta": "aceite"}, format="json").status_code == 202
    from aplicaciones.cuentas.models import Usuario
    administrador_usuario = Usuario.objects.create_user(
        email="administrador-s5@prueba.mx", password="contrasena-solo-para-pruebas-1",
        nombre="Administrador", rol="R-05", pyme=None,
    )
    administrador = cliente_de(administrador_usuario)
    assert administrador.post(URL, {"contexto_tipo": "alerta", "contexto_id": alerta.pk,
                                "pregunta": "aceite"}, format="json").status_code == 403


def test_otra_pyme_no_ve_la_conversacion(cliente_de, crear_usuario, pyme_a, pyme_b, alerta):
    admin = cliente_de(crear_usuario("R-04", pyme_a))
    conversacion_id = admin.post(URL, {"contexto_tipo": "alerta", "contexto_id": alerta.pk,
                                       "pregunta": "aceite"}, format="json").json()["id"]
    otra = cliente_de(crear_usuario("R-04", pyme_b, email="otra-s5@prueba.mx"))
    assert otra.get(f"{URL}{conversacion_id}/").status_code == 404


def test_se_reutiliza_la_conversacion_abierta(cliente_de, crear_usuario, pyme_a, alerta):
    cliente = cliente_de(crear_usuario("R-04", pyme_a))
    cuerpo = {"contexto_tipo": "alerta", "contexto_id": alerta.pk, "pregunta": "aceite"}
    primera = cliente.post(URL, cuerpo, format="json").json()
    segunda = cliente.post(URL, {**cuerpo, "pregunta": "filtro"}, format="json").json()
    assert primera["id"] == segunda["id"]
    mensajes = cliente.get(f"{URL}{primera['id']}/").json()
    assert len([m for m in mensajes if m['rol'] == 'persona']) == 2


def test_una_pregunta_invalida_no_consume_cuota(cliente_de, crear_usuario, pyme_a, alerta):
    """DT-98: se valida antes de descontar; un 404 no gasta cupo de la hora."""
    cliente = cliente_de(crear_usuario("R-04", pyme_a))
    for _ in range(25):
        r = cliente.post(URL, {"contexto_tipo": "alerta", "contexto_id": 999999, "pregunta": "x"}, format="json")
        assert r.status_code == 404
    r = cliente.post(URL, {"contexto_tipo": "alerta", "contexto_id": alerta.pk, "pregunta": "aceite"}, format="json")
    assert r.status_code == 202


def test_el_turno_once_de_una_conversacion_es_429(cliente_de, crear_usuario, pyme_a, alerta, monkeypatch):
    """DT-98: el tope de 10 turnos también se cuenta antes de crear el mensaje."""
    monkeypatch.setattr(servicio, "lanzar", lambda fn: None)
    cliente = cliente_de(crear_usuario("R-04", pyme_a))
    creada = cliente.post(URL, {"contexto_tipo": "alerta", "contexto_id": alerta.pk, "pregunta": "0"},
                          format="json").json()
    for n in range(1, 10):
        assert cliente.post(f"{URL}{creada['id']}/mensajes/", {"contexto_tipo": "alerta", "contexto_id": alerta.pk,
                                                              "pregunta": str(n)}, format="json").status_code == 202
    r = cliente.post(f"{URL}{creada['id']}/mensajes/", {"contexto_tipo": "alerta", "contexto_id": alerta.pk,
                                                       "pregunta": "once"}, format="json")
    assert r.status_code == 429


def test_limite_de_ritmo_por_usuario(cliente_de, crear_usuario, pyme_a, alerta):
    cliente = cliente_de(crear_usuario("R-04", pyme_a))
    cuerpo = {"contexto_tipo": "alerta", "contexto_id": alerta.pk, "pregunta": "aceite"}
    for _ in range(20):
        assert cliente.post(URL, {**cuerpo, "pregunta": "aceite"}, format="json").status_code == 202
    assert cliente.post(URL, cuerpo, format="json").status_code == 429


def test_contexto_de_mantenimiento_lleva_la_maquina(cliente_de, crear_usuario, pyme_a, maquina_a, monkeypatch):
    vistos = []

    def responder(contexto, traza_id):
        vistos.append(contexto)
        return RESPUESTA

    monkeypatch.setattr(servicio, "_responder_por_http", responder)
    cliente = cliente_de(crear_usuario("R-04", pyme_a))
    r = cliente.post(URL, {"contexto_tipo": "mantenimiento", "contexto_id": maquina_a.pk,
                           "pregunta": "¿qué mantenimiento toca?"}, format="json")
    assert r.status_code == 202
    mensaje = MensajeDeConversacion.objects.de(pyme_a).get(pk=r.json()["mensaje_id"])
    servicio.procesar_mensaje(mensaje, "¿qué mantenimiento toca?", responder=responder)
    assert vistos[0]["maquina_id"] == maquina_a.pk and vistos[0]["alerta_id"] is None


def test_el_trabajo_del_hilo_abre_y_cierra_su_conexion(monkeypatch):
    """DT-101: el hilo del lanzador no puede dejar retenida la conexión de la petición."""
    llamadas = []
    monkeypatch.setattr(servicio, "close_old_connections", lambda: llamadas.append(1))

    servicio._en_hilo(lambda: None)()

    assert llamadas == [1, 1]


def test_un_mensaje_en_proceso_abandonado_se_recupera(crear_usuario, pyme_a, alerta):
    """DT-101: si el proceso muere, el mensaje no queda en_proceso para siempre."""
    usuario = crear_usuario("R-04", pyme_a)
    conversacion = Conversacion.objects.create(pyme=pyme_a, usuario=usuario,
                                               contexto_tipo="alerta", contexto_id=alerta.pk)
    viejo = servicio.enviar_mensaje(conversacion, "primera")
    MensajeDeConversacion.objects.de(pyme_a).filter(pk=viejo.pk).update(
        creado_en=timezone.now() - timedelta(hours=1))

    servicio.enviar_mensaje(conversacion, "segunda")

    viejo.refresh_from_db()
    assert viejo.estado == "incompleto"


def test_responder_firma_con_la_pyme_del_contexto(monkeypatch):
    from nucleo_comun import cliente_interno
    """DT-90: el token de C-03 hacia C-04 lleva la PYME de la conversación, no 0."""
    import jwt
    from cryptography.hazmat.primitives import serialization

    from aplicaciones.conversaciones import cliente as cliente_c04
    from tests.claves import PARES

    monkeypatch.setenv("URL_AGENTES", "https://ms-agentes:8443")
    monkeypatch.setenv("JWT_SA_02_PRIVADA", PARES["SA-02"].private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption()).decode())
    monkeypatch.setattr(cliente_interno, "contexto_tls_interno", lambda: None)
    visto = {}

    class Respuesta:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return b'{"estado": "completo", "respuesta": "ok", "citas": [], "traza_id": "t"}'

    def urlopen(peticion, timeout, context):
        visto["token"] = peticion.headers["Authorization"].split()[1]
        return Respuesta()

    monkeypatch.setattr("urllib.request.urlopen", urlopen)
    assert cliente_c04.responder({"pyme_id": 7}, "traza")["respuesta"] == "ok"
    datos = jwt.decode(visto["token"], PARES["SA-02"].public_key(), algorithms=["EdDSA"],
                       options={"verify_aud": False})
    assert datos["pyme"] == 7 and datos["sub"] == "SA-02"


def test_contexto_estable_tiene_hash_e_invalida_al_cambiar(pyme_a, maquina_a, settings):
    from aplicaciones.componentes.models import FichaDeModelo
    maquina_a.marca, maquina_a.modelo = "Haas", "VF-2"
    maquina_a.save()
    ficha = FichaDeModelo.objects.create(pyme=pyme_a, marca="Haas", modelo="VF-2", aprobado=True,
                                         mantenimiento=[{"tarea": "Cambiar aceite", "meses": 6}])
    settings.CAG_HABILITADA = True
    primero = servicio.contexto_estable(pyme_a, maquina_a.pk)
    assert primero["referencia"] == f"F-{ficha.pk}" and primero["hash"]
    ficha.mantenimiento = [{"tarea": "Cambiar aceite", "meses": 12}]
    ficha.save()
    assert servicio.contexto_estable(pyme_a, maquina_a.pk)["hash"] != primero["hash"]
    settings.CAG_HABILITADA = False
    assert servicio.contexto_estable(pyme_a, maquina_a.pk) is None
