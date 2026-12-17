"""Verificador de tokens de servicio (ADR 0006 v2): qué acepta y qué rechaza, y qué queda en el registro."""
import base64
import json
import logging
import time
from types import SimpleNamespace

import jwt
import pytest
from fastapi import HTTPException

from seguridad_servicio.pruebas.claves import AUDIENCIA, PARES, publicas, token
from seguridad_servicio.verificador import CuentaDeServicio, registrar_denegacion, verificador_de_servicio


def peticion(autorizacion: str | None = None, *, metodo: str = "POST", ruta: str = "/v1/evaluar"):
    cabeceras = {} if autorizacion is None else {"authorization": autorizacion}
    return SimpleNamespace(headers=cabeceras, method=metodo,
                           url=SimpleNamespace(path=ruta), client=SimpleNamespace(host="10.0.0.1"))


def rechaza(publicas_, autorizacion):
    with pytest.raises(HTTPException) as exc:
        verificador_de_servicio(publicas_)(peticion(autorizacion))
    assert exc.value.status_code == 401
    assert exc.value.headers == {"WWW-Authenticate": "Bearer"}
    return exc.value


def test_token_valido_devuelve_la_cuenta_el_alcance_y_la_pyme():
    verificar = verificador_de_servicio(publicas("SA-03"))
    cuenta = verificar(peticion(f"Bearer {token('SA-03', scope='alertas:crear lecturas:leer', pyme=7)}"))
    assert cuenta == CuentaDeServicio("SA-03", frozenset({"alertas:crear", "lecturas:leer"}), 7)
    assert isinstance(cuenta.alcances, frozenset)


def test_sin_cabecera_autorizacion_rechaza():
    rechaza(publicas("SA-03"), None)


def test_esquema_distinto_de_bearer_rechaza():
    rechaza(publicas("SA-03"), f"Basic {token('SA-03')}")


def test_kid_desconocido_rechaza_y_lo_registra_recortado():
    exc = rechaza(publicas("SA-03"), f"Bearer {token('SA-03', kid='SA-99', clave=PARES['SA-03'])}")
    assert exc.evento == "token_de_servicio_rechazado"
    largo = "x" * 60
    exc = rechaza(publicas("SA-03"), f"Bearer {token('SA-03', kid=largo)}")
    assert exc.kid == largo[:40]


def token_con_kid_no_textual():
    """DT-97: PyJWT no deja emitirlo, así que el JWS se arma a mano con `kid` como lista."""
    def b64(datos):
        return base64.urlsafe_b64encode(datos).rstrip(b"=").decode()

    ahora = int(time.time())
    cabecera = b64(json.dumps({"alg": "EdDSA", "kid": ["SA-03"]}).encode())
    cuerpo = b64(json.dumps({"sub": "SA-03", "scope": "lecturas:leer", "pyme": 1, "iat": ahora,
                             "exp": ahora + 300, "aud": AUDIENCIA, "iss": "fabpilot", "jti": "x"}).encode())
    firma = b64(PARES["SA-03"].sign(f"{cabecera}.{cuerpo}".encode()))
    return f"{cabecera}.{cuerpo}.{firma}"


def test_kid_que_no_es_texto_rechaza():
    rechaza(publicas("SA-03"), f"Bearer {token_con_kid_no_textual()}")


def test_emisor_desconocido_rechaza():
    rechaza(publicas("SA-03"), f"Bearer {token('SA-03', iss='atacante')}")


def test_un_jti_reutilizado_rechaza():
    """DT-97: un token robado no se puede reusar dentro de su vida."""
    verificar = verificador_de_servicio(publicas("SA-03"))
    cabecera = f"Bearer {token('SA-03')}"
    verificar(peticion(cabecera))
    with pytest.raises(HTTPException) as exc:
        verificar(peticion(cabecera))
    assert exc.value.status_code == 401


def test_sub_distinto_del_kid_rechaza():
    rechaza(publicas("SA-03"), f"Bearer {token('SA-03', sub='SA-02')}")


@pytest.mark.parametrize("pyme", [True, False, "7", 7.0, None])
def test_pyme_que_no_es_entero_rechaza(pyme):
    rechaza(publicas("SA-03"), f"Bearer {token('SA-03', pyme=pyme)}")


@pytest.mark.parametrize("claim", ["exp", "sub", "scope", "pyme", "aud", "iss", "iat", "jti"])
def test_falta_un_claim_obligatorio_rechaza(claim):
    rechaza(publicas("SA-03"), f"Bearer {token('SA-03', sin=(claim,))}")


def test_token_vencido_rechaza():
    rechaza(publicas("SA-03"), f"Bearer {token('SA-03', exp=1)}")


def test_audiencia_distinta_rechaza():
    rechaza(publicas("SA-03"), f"Bearer {token('SA-03', aud='ms-prediccion')}")


def test_emisor_o_jti_vacios_rechazan():
    rechaza(publicas("SA-03"), f"Bearer {token('SA-03', iss='')}")
    rechaza(publicas("SA-03"), f"Bearer {token('SA-03', jti='')}")


def test_vida_mayor_a_300_segundos_rechaza():
    rechaza(publicas("SA-03"), f"Bearer {token('SA-03', iat=1, exp=9999999999)}")


def test_verificador_acepta_la_audiencia_del_servicio():
    verificar = verificador_de_servicio(publicas("SA-03"), audiencia="ms-telemetria")
    cuenta = verificar(peticion(f"Bearer {token('SA-03', aud='ms-telemetria')}"))
    assert cuenta.cuenta == "SA-03"


def test_alg_distinto_de_eddsa_rechaza():
    falso = jwt.encode({"sub": "SA-03", "scope": "x", "pyme": 1, "exp": 9999999999}, "secreto-de-prueba-suficientemente-largo", algorithm="HS256",
                       headers={"kid": "SA-03"})
    rechaza(publicas("SA-03"), f"Bearer {falso}")


def test_registrar_denegacion_escribe_una_linea_json_sin_el_token(caplog):
    caplog.set_level(logging.WARNING, logger="seguridad")
    exc = rechaza(publicas("SA-03"), f"Bearer {token('SA-03', kid='SA-99')}")
    registrar_denegacion(peticion(f"Bearer {token('SA-03', kid='SA-99')}"), exc)
    assert len(caplog.records) == 1
    datos = json.loads(caplog.records[0].message)
    datos.pop("ts")  # varía en cada línea; el resto es el sobre fijo (DT-82)
    assert datos == {"nivel": "WARNING", "logger": "seguridad",
                     "evento": "token_de_servicio_rechazado", "estado": 401, "metodo": "POST",
                     "ruta": "/v1/evaluar", "ip": "10.0.0.1", "kid": "SA-99"}
    assert "Bearer" not in caplog.text


def test_un_kid_con_caracteres_de_log_se_sanea_antes_de_escribir(caplog):
    """WP-01b/S4: el `kid` lo manda el cliente; sin sanear puede cerrar una línea JSON y falsificar otra."""
    caplog.set_level(logging.WARNING, logger="seguridad")
    exc = HTTPException(401, "x")
    exc.evento, exc.kid = "token_de_servicio_rechazado", 'a\nb@"c'
    registrar_denegacion(peticion(), exc)

    [registro] = caplog.records
    assert "\n" not in registro.message and "@" not in registro.message and '"c' not in registro.message
    datos = json.loads(registro.message)
    assert datos["kid"] == "a_b__c"


def test_un_429_se_registra_como_limite_de_ritmo(caplog):
    """WP-01b/S4: el límite de ritmo también es una denegación auditada (A09:2025)."""
    caplog.set_level(logging.WARNING, logger="seguridad")
    registrar_denegacion(peticion(), HTTPException(429, "x"))

    [registro] = caplog.records
    datos = json.loads(registro.message)
    assert datos["evento"] == "limite_de_ritmo" and datos["estado"] == 429
    assert registro.levelname == "WARNING"


@pytest.mark.parametrize("estado", [400, 404, 422, 500])
def test_registrar_denegacion_ignora_los_estados_que_no_son_401_ni_403(caplog, estado):
    caplog.set_level(logging.WARNING, logger="seguridad")
    registrar_denegacion(peticion(), HTTPException(estado, "x"))
    assert not caplog.records


def test_el_registro_de_seguridad_lleva_el_mismo_sobre_que_el_nucleo(caplog):
    """DT-82: una línea del núcleo y una del servicio se leen igual: ts, nivel, logger y el evento."""
    caplog.set_level(logging.WARNING, logger="seguridad")
    registrar_denegacion(peticion(), HTTPException(401, "x"))

    [registro] = caplog.records
    datos = json.loads(registro.message)
    assert set(datos) == {"ts", "nivel", "logger", "evento", "estado", "metodo", "ruta", "ip"}
    assert datos["nivel"] == "WARNING" and datos["logger"] == "seguridad"
    assert datos["evento"] == "solicitud_denegada" and datos["ts"].endswith("+00:00")


def test_el_problema_es_rfc_9457_con_su_tipo_de_medio():
    """ADR 0016: un solo cuerpo de error en todos los servicios, con miembros de extensión."""
    from seguridad_servicio.verificador import problema

    r = problema(403, "No puedes consultar eso.", campos=["pyme_id"])
    assert r.media_type == "application/problem+json"
    assert json.loads(r.body) == {"type": "about:blank", "title": "Forbidden", "status": 403,
                                  "detail": "No puedes consultar eso.", "campos": ["pyme_id"]}
    assert problema(500, "x", campos=[]).media_type == "application/problem+json"  # la extensión vacía no se envía


def test_las_respuestas_de_error_declaran_el_tipo_de_medio_del_contrato():
    from seguridad_servicio.verificador import RESPUESTAS_DE_ERROR

    assert set(RESPUESTAS_DE_ERROR) == {401, 403, 422, 500}
    assert all("application/problem+json" in r["content"] for r in RESPUESTAS_DE_ERROR.values())
    assert RESPUESTAS_DE_ERROR[401]["content"]["application/problem+json"]["schema"]["required"] == [
        "type", "title", "status", "detail"]


def test_fecha_utc_se_serializa_con_z_sin_importar_el_offset_de_entrada():
    """ADR 0016: la API habla UTC con `Z`; el offset local se normaliza, no se emite."""
    from datetime import datetime, timedelta, timezone

    from pydantic import BaseModel

    from seguridad_servicio.formato import FechaUTC

    class Muestra(BaseModel):
        cuando: FechaUTC

    m = Muestra(cuando=datetime(2026, 12, 11, 9, 58, tzinfo=timezone(timedelta(hours=-6))))
    assert m.model_dump_json() == '{"cuando":"2026-12-11T15:58:00Z"}'
    assert "format" not in Muestra.model_json_schema()["properties"]["cuando"] or \
        Muestra.model_json_schema()["properties"]["cuando"]["format"] == "date-time"
