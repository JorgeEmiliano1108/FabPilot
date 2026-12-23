"""S2 / AU-2 / DT-54 (A09:2025): los eventos de seguridad se registran una vez, en JSON, en el logger `seguridad`, y nunca llevan datos
personales: el correo aparece solo como huella y no se escribe ninguna contraseña ni token. Los 401, 403 y 429 pasan todos por el manejador
de errores; los casos que saben más (acceso fallido, bloqueo, refresh reutilizado, token de servicio) solo le ponen nombre y campos."""
import json
import logging

import pytest
from rest_framework.test import APIClient

from nucleo_comun.roles import Rol
from tests.claves import token as firmar
from tests.conftest import CLAVE

ACCESO, REFRESCO, SALIDA = "/api/v1/auth/token/", "/api/v1/auth/refresh/", "/api/v1/auth/logout/"
MALA = "contrasena-equivocada-que-no-debe-salir-en-el-log"


@pytest.fixture
def eventos(caplog):
    caplog.set_level(logging.INFO, logger="seguridad")

    def leer():
        return [r.campos for r in caplog.records if r.name == "seguridad"]
    return leer


def entrar(email, password=MALA):
    return APIClient().post(ACCESO, {"email": email, "password": password}, format="json")


def test_la_respuesta_y_el_evento_llevan_el_id_de_la_solicitud(crear_usuario, pyme_a, eventos):
    u = crear_usuario(Rol.TECNICO, pyme_a)
    r = APIClient().post(ACCESO, {"email": u.email, "password": MALA}, format="json", HTTP_X_REQUEST_ID="abc-123")
    assert r.headers["X-Request-ID"] == "abc-123"
    [e] = eventos()
    assert e["solicitud"] == "abc-123"


def test_un_acceso_fallido_se_registra_una_vez_con_la_huella_y_sin_datos_personales(crear_usuario, pyme_a, eventos, caplog):
    u = crear_usuario(Rol.TECNICO, pyme_a)
    assert entrar(u.email).status_code == 401
    [e] = eventos()
    assert e["evento"] == "acceso_fallido" and e["estado"] == 401 and e["ruta"] == ACCESO and len(e["huella"]) == 12
    assert u.email not in caplog.text and MALA not in caplog.text


def test_el_quinto_fallo_registra_el_bloqueo_y_el_sexto_intento_se_registra_como_bloqueado(crear_usuario, pyme_a, eventos, caplog):
    u = crear_usuario(Rol.TECNICO, pyme_a)
    for _ in range(5):
        entrar(u.email)
    nombres = [e["evento"] for e in eventos()]
    assert nombres.count("cuenta_bloqueada") == 1 and nombres.count("acceso_fallido") == 5
    assert entrar(u.email, CLAVE).status_code == 429
    assert eventos()[-1]["evento"] == "acceso_bloqueado" and eventos()[-1]["estado"] == 429
    assert u.email not in caplog.text and CLAVE not in caplog.text        # ni el aviso de bloqueo ni el del intento bloqueado llevan el correo
    assert {e["huella"] for e in eventos()} == {eventos()[0]["huella"]}   # la misma persona, la misma huella en todos los eventos


def test_un_acceso_correcto_se_registra_en_info_sin_el_correo(crear_usuario, pyme_a, eventos, caplog):
    u = crear_usuario(Rol.TECNICO, pyme_a)
    assert entrar(u.email, CLAVE).status_code == 200
    [e] = eventos()
    assert e["evento"] == "acceso_correcto" and len(e["huella"]) == 12
    assert u.email not in caplog.text and CLAVE not in caplog.text


def test_un_refresh_reutilizado_y_uno_invalido_se_distinguen(crear_usuario, pyme_a, eventos):
    u = crear_usuario(Rol.TECNICO, pyme_a)
    refresh = entrar(u.email, CLAVE).json()["refresh"]
    APIClient().post(REFRESCO, {"refresh": refresh}, format="json")
    APIClient().post(REFRESCO, {"refresh": refresh}, format="json")              # reutilizado: posible robo
    APIClient().post(REFRESCO, {"refresh": "no-es-un-token"}, format="json")
    nombres = [e["evento"] for e in eventos()]
    assert nombres[-2:] == ["refresh_reutilizado", "refresh_rechazado"]


def test_el_cierre_de_sesion_se_registra(crear_usuario, pyme_a, eventos):
    u = crear_usuario(Rol.TECNICO, pyme_a)
    refresh = entrar(u.email, CLAVE).json()["refresh"]
    APIClient().post(SALIDA, {"refresh": refresh}, format="json")
    assert eventos()[-1]["evento"] == "cierre_de_sesion"


def test_un_403_por_rol_se_registra_con_usuario_y_rol(crear_usuario, cliente_de, pyme_a, eventos):
    u = crear_usuario(Rol.OPERADOR_PLATAFORMA, None)
    cliente = cliente_de(u)
    eventos_antes = len(eventos())
    assert cliente.post("/api/v1/borradores/1/aprobar/", {}, format="json").status_code == 403
    e = eventos()[eventos_antes]
    assert e["evento"] == "solicitud_denegada" and e["estado"] == 403 and e["usuario"] == u.pk and e["rol"] == Rol.OPERADOR_PLATAFORMA.value
    assert e["ruta"] == "/api/v1/borradores/1/aprobar/" and e["metodo"] == "POST"


def test_un_404_no_es_un_evento_de_seguridad(crear_usuario, cliente_de, pyme_a, eventos):
    cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))     # iniciar sesión ya registró un acceso_correcto, que no se cuenta aquí
    antes = len(eventos())
    assert cliente.get("/api/v1/maquinas/999999/").status_code == 404
    assert eventos()[antes:] == []


def test_un_401_sin_credenciales_se_registra_sin_usuario(db, eventos):
    assert APIClient().get("/api/v1/maquinas/").status_code == 401
    [e] = eventos()
    assert e["evento"] == "solicitud_denegada" and e["estado"] == 401 and e.get("usuario") is None


def test_un_token_de_servicio_rechazado_se_registra_con_el_kid_recortado(db, eventos):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION="Bearer " + firmar("SA-03", kid="K" * 100, sub="SA-03"))
    assert c.post("/api/interno/v1/alertas/", {}, format="json").status_code == 401
    [e] = eventos()
    assert e["evento"] == "token_de_servicio_rechazado" and e["kid"] == "K" * 40


def test_una_cuenta_de_servicio_sin_alcance_se_registra_como_403_con_la_cuenta(db, eventos):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION="Bearer " + firmar("SA-03", scope="otra:cosa"))
    assert c.post("/api/interno/v1/alertas/", {}, format="json").status_code == 403
    [e] = eventos()
    assert e["evento"] == "solicitud_denegada" and e["estado"] == 403 and e["cuenta"] == "SA-03"


def test_el_formato_json_es_una_sola_linea_valida_aunque_el_dato_traiga_saltos_de_linea():
    from nucleo_comun.registro import FormatoJson
    r = logging.LogRecord("seguridad", logging.WARNING, __file__, 1, "x", None, None)
    r.campos = {"evento": "prueba", "kid": "linea1\nlinea2 á", "objeto": object}
    salida = FormatoJson().format(r)
    assert "\n" not in salida
    d = json.loads(salida)
    assert d["evento"] == "prueba" and d["nivel"] == "WARNING" and d["logger"] == "seguridad" and d["kid"] == "linea1\nlinea2 á" and "ts" in d


def test_toda_linea_del_registro_lleva_el_id_de_la_solicitud_en_curso():
    """DT-82: no solo los eventos de seguridad; también las líneas del framework (`django.request`) se unen por `solicitud`."""
    from nucleo_comun import correlacion
    from nucleo_comun.registro import FormatoJson
    r = logging.LogRecord("django.request", logging.WARNING, __file__, 1, "Unauthorized: /x", None, None)
    token = correlacion._solicitud.set("a" * 32)
    try:
        con_id = json.loads(FormatoJson().format(r))
    finally:
        correlacion._solicitud.reset(token)
    sin_id = json.loads(FormatoJson().format(r))

    assert con_id["solicitud"] == "a" * 32 and con_id["mensaje"] == "Unauthorized: /x"
    assert "solicitud" not in sin_id, "fuera de una petición no se inventa un ID"


def test_el_registro_esta_configurado_en_json_hacia_la_salida_estandar():
    from django.conf import settings
    assert settings.LOGGING["formatters"]["json"]["()"] == "nucleo_comun.registro.FormatoJson"
    assert settings.LOGGING["root"]["handlers"] == ["consola"] and settings.LOGGING["loggers"]["seguridad"]["level"] == "INFO"
