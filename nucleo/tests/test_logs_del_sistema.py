"""ADR 0042 y RNF-06: R-05 observa logs técnicos enmascarados; los roles de PYME no."""
import time
from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from aplicaciones.observacion.models import RegistroDeSistema
from tests.claves import token as firmar

URL = "/api/observacion/v1/logs/"
INTERNO = "/api/interno/v1/logs/"


def _log(**extra):
    datos = dict(componente="ms-agentes", nivel="info", evento="conversacion",
                 mensaje="Respuesta generada", solicitud="req-1")
    datos.update(extra)
    return RegistroDeSistema.objects.create(**datos)


def _token(scope="logs:escribir", cuenta="SA-02"):
    return firmar(cuenta, scope=scope, exp=int(time.time()) + 300)


def test_r05_lee_los_logs_y_los_demas_roles_no(cliente_de, crear_usuario, pyme_a):
    _log()
    administrador = cliente_de(crear_usuario("R-05", None))
    r = administrador.get(URL)
    assert r.status_code == 200
    assert r.json()["logs"][0]["componente"] == "ms-agentes"

    admin = cliente_de(crear_usuario("R-04", pyme_a))
    assert admin.get(URL).status_code == 403


def test_filtra_por_nivel_componente_solicitud_y_texto(cliente_de, crear_usuario):
    _log(nivel="error", componente="ms-prediccion", mensaje="Fallo de lote", solicitud="req-2")
    _log(nivel="info", componente="ms-agentes", mensaje="Respuesta generada", solicitud="req-1")
    administrador = cliente_de(crear_usuario("R-05", None))

    assert [x["mensaje"] for x in administrador.get(URL, {"nivel": "error"}).json()["logs"]] == ["Fallo de lote"]
    assert [x["componente"] for x in administrador.get(URL, {"componente": "ms-agentes"}).json()["logs"]] == ["ms-agentes"]
    assert [x["solicitud"] for x in administrador.get(URL, {"solicitud": "req-2"}).json()["logs"]] == ["req-2"]
    assert [x["mensaje"] for x in administrador.get(URL, {"q": "lote"}).json()["logs"]] == ["Fallo de lote"]


def test_un_limite_invalido_es_400_no_500(cliente_de, crear_usuario):
    administrador = cliente_de(crear_usuario("R-05", None))
    for valor in ("abc", "-5", "0", "101"):
        assert administrador.get(URL, {"limite": valor}).status_code == 400, valor


def test_el_mensaje_se_enmascara_al_leer(cliente_de, crear_usuario):
    _log(mensaje="Fallo con juan@ejemplo.mx y token abcdefghijklmnopqrstuvwxyz012345")
    administrador = cliente_de(crear_usuario("R-05", None))
    texto = str(administrador.get(URL).json())
    assert "juan@ejemplo.mx" not in texto
    assert "abcdefghijklmnopqrstuvwxyz012345" not in texto


def test_el_ingreso_de_servicio_exige_token_alcance_y_enmascara(db):
    c = APIClient()
    cuerpo = {"eventos": [{"nivel": "error", "componente": "ms-agentes", "evento": "conversacion",
                           "mensaje": "Fallo con juan@ejemplo.mx", "solicitud": "req-9", "traza_id": "tr-1"}]}

    assert c.post(INTERNO, cuerpo, format="json").status_code == 401
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {_token(scope='otra:cosa')}")
    assert c.post(INTERNO, cuerpo, format="json").status_code == 403
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {_token()}")
    assert c.post(INTERNO, cuerpo, format="json").status_code == 201

    registro = RegistroDeSistema.objects.get()
    assert registro.componente == "ms-agentes" and registro.nivel == "error"
    assert registro.solicitud == "req-9" and registro.traza_id == "tr-1"
    assert "juan@ejemplo.mx" not in registro.mensaje


def test_un_lote_de_ingreso_no_pasa_de_50_eventos(db):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {_token()}")
    eventos = [{"nivel": "info", "componente": "ms-agentes", "mensaje": f"evento {i}"} for i in range(51)]
    r = c.post(INTERNO, {"eventos": eventos}, format="json")
    assert r.status_code == 400
    assert r["Content-Type"].startswith("application/problem+json"), r["Content-Type"]


@pytest.mark.parametrize("cuerpo", [
    {"eventos": "no-es-lista"},
    {"eventos": []},
    {"eventos": ["no-es-objeto"]},
    {"eventos": [{"nivel": "info", "componente": "", "mensaje": "x"}]},
])
def test_un_lote_de_ingreso_invalido_es_400_en_problem_json(db, cuerpo):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {_token()}")
    r = c.post(INTERNO, cuerpo, format="json")
    assert r.status_code == 400
    assert r["Content-Type"].startswith("application/problem+json"), r["Content-Type"]


def test_la_retencion_borra_lo_viejo_y_conserva_lo_nuevo(db):
    from django.core.management import call_command
    from django.db import connection

    # El trigger prohíbe UPDATE: la fila vieja se inserta ya con su fecha, como haría el paso del tiempo.
    with connection.cursor() as cursor:
        cursor.execute(
            "INSERT INTO observacion_registro_sistema (creado, nivel, componente, evento, mensaje, solicitud, traza_id) "
            "VALUES (%s, 'info', 'ms-agentes', '', 'Antiguo', '', '')",
            [timezone.now() - timedelta(days=10)])
    _log(mensaje="Reciente")

    call_command("depurar_logs", "--dias", "7")

    assert [r.mensaje for r in RegistroDeSistema.objects.all()] == ["Reciente"]


def test_la_retencion_por_maximo_conserva_lo_nuevo(db):
    from django.core.management import call_command

    _log(mensaje="Viejo")
    _log(mensaje="Reciente")

    call_command("depurar_logs", "--maximo", "1")

    assert [r.mensaje for r in RegistroDeSistema.objects.all()] == ["Reciente"]
