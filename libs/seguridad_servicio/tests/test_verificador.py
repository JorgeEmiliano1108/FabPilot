"""Verificador de tokens de servicio (ADR 0006 v2): qué acepta y qué rechaza, y qué queda en el registro."""
import logging
from types import SimpleNamespace

import jwt
import pytest
from fastapi import HTTPException

from seguridad_servicio.pruebas.claves import PARES, publicas, token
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


def test_kid_desconocido_rechaza_y_lo_registra_recortado(caplog):
    caplog.set_level(logging.WARNING, logger="seguridad")
    exc = rechaza(publicas("SA-03"), f"Bearer {token('SA-03', kid='SA-99', clave=PARES['SA-03'])}")
    assert exc.evento == "token_de_servicio_rechazado"
    largo = "x" * 60
    exc = rechaza(publicas("SA-03"), f"Bearer {token('SA-03', kid=largo)}")
    registrar_denegacion(peticion(f"Bearer {token('SA-03', kid=largo)}"), exc)
    assert caplog.records[0].campos["kid"] == largo[:40]


def test_sub_distinto_del_kid_rechaza():
    rechaza(publicas("SA-03"), f"Bearer {token('SA-03', sub='SA-02')}")


@pytest.mark.parametrize("pyme", [True, False, "7", 7.0, None])
def test_pyme_que_no_es_entero_rechaza(pyme):
    rechaza(publicas("SA-03"), f"Bearer {token('SA-03', pyme=pyme)}")


@pytest.mark.parametrize("claim", ["exp", "sub", "scope", "pyme"])
def test_falta_un_claim_obligatorio_rechaza(claim):
    rechaza(publicas("SA-03"), f"Bearer {token('SA-03', sin=(claim,))}")


def test_token_vencido_rechaza():
    rechaza(publicas("SA-03"), f"Bearer {token('SA-03', exp=1)}")


def test_alg_distinto_de_eddsa_rechaza():
    falso = jwt.encode({"sub": "SA-03", "scope": "x", "pyme": 1, "exp": 9999999999}, "secreto-de-prueba-suficientemente-largo", algorithm="HS256",
                       headers={"kid": "SA-03"})
    rechaza(publicas("SA-03"), f"Bearer {falso}")


def test_registrar_denegacion_escribe_una_linea_sin_el_token(caplog):
    caplog.set_level(logging.WARNING, logger="seguridad")
    exc = rechaza(publicas("SA-03"), f"Bearer {token('SA-03', kid='SA-99')}")
    registrar_denegacion(peticion(f"Bearer {token('SA-03', kid='SA-99')}"), exc)
    assert len(caplog.records) == 1
    datos = caplog.records[0].campos
    assert datos == {"evento": "token_de_servicio_rechazado", "estado": 401, "metodo": "POST", "ruta": "/v1/evaluar",
                     "ip": "10.0.0.1", "kid": "SA-99"}
    assert "Bearer" not in caplog.text


def test_un_kid_con_caracteres_raros_se_sanea(caplog):
    caplog.set_level(logging.WARNING, logger="seguridad")
    exc = rechaza(publicas("SA-03"), f"Bearer {token('SA-03', kid='a@b')}")
    registrar_denegacion(peticion(f"Bearer {token('SA-03', kid='a@b')}"), exc)
    assert caplog.records[0].campos["kid"] == "a_b" and "@" not in caplog.text


def test_un_429_se_registra_como_limite_de_ritmo(caplog):
    caplog.set_level(logging.WARNING, logger="seguridad")
    registrar_denegacion(peticion(""), HTTPException(429))
    [registro] = caplog.records
    assert registro.campos["evento"] == "limite_de_ritmo" and registro.campos["estado"] == 429 and registro.levelname == "WARNING"


@pytest.mark.parametrize("estado", [400, 404, 422, 500])
def test_registrar_denegacion_ignora_los_estados_que_no_son_401_ni_403(caplog, estado):
    caplog.set_level(logging.WARNING, logger="seguridad")
    registrar_denegacion(peticion(), HTTPException(estado, "x"))
    assert not caplog.records


def test_rechaza_token_de_otra_audiencia_o_sin_claims_de_control():
    """DT-62: aud, iss, iat y jti son obligatorios; la vida del token no pasa de 300 s."""
    from seguridad_servicio.pruebas.claves import PARES as P

    verificar = verificador_de_servicio(publicas("SA-03"), audiencia="C-03")
    ahora = int(__import__("time").time())
    base = dict(sub="SA-03", scope="alertas:crear", pyme=1, aud="C-03", iss="fabpilot", iat=ahora, jti="jti-1234567890abcdef", exp=ahora + 300)
    valido = jwt.encode(base, P["SA-03"], algorithm="EdDSA", headers={"kid": "SA-03"})
    assert verificar(peticion(f"Bearer {valido}")).cuenta == "SA-03"

    for cambio in ({"aud": "otro"}, {"iss": "otro"}, {"iat": ahora - 400, "exp": ahora + 300}, {}, {"jti": ""}):
        datos = base | cambio
        if cambio == {}:
            for k in ("aud", "iss", "iat", "jti"):
                datos.pop(k, None)
        t = jwt.encode(datos, P["SA-03"], algorithm="EdDSA", headers={"kid": "SA-03"})
        rechaza(publicas("SA-03"), f"Bearer {t}")
