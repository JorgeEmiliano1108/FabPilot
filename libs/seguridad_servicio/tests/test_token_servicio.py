"""Emisor del token de servicio (ADR 0006 v2): cabecera `kid`, `sub`, `scope`, `pyme` y vencimiento corto."""
import jwt

from seguridad_servicio.pruebas.claves import PARES
from seguridad_servicio.token_servicio import emitir


def test_emitir_firma_como_la_cuenta_con_kid_y_vencimiento():
    token = emitir("SA-03", PARES["SA-03"], "alertas:crear", 7)
    cabecera = jwt.get_unverified_header(token)
    datos = jwt.decode(token, PARES["SA-03"].public_key(), algorithms=["EdDSA"], audience="fabpilot")
    assert cabecera["kid"] == "SA-03"
    assert (datos["sub"], datos["scope"], datos["pyme"]) == ("SA-03", "alertas:crear", 7)
    assert 0 < datos["exp"] - int(__import__("time").time()) <= 300


def test_emitir_acepta_otra_vigencia():
    token = emitir("SA-02", PARES["SA-02"], "lecturas:leer", 1, vigencia_s=60)
    datos = jwt.decode(token, PARES["SA-02"].public_key(), algorithms=["EdDSA"], audience="fabpilot")
    assert 0 < datos["exp"] - int(__import__("time").time()) <= 60


def test_emitir_lleva_audiencia_emisor_iat_y_jti():
    """DT-62: la audiencia es el destino, no un valor compartido por todos los servicios."""
    token = emitir("SA-02", PARES["SA-02"], "lecturas:leer", 1, audiencia="ms-telemetria", emisor="ms-agentes")
    datos = jwt.decode(token, PARES["SA-02"].public_key(), algorithms=["EdDSA"], audience="ms-telemetria")
    assert datos["aud"] == "ms-telemetria"
    assert datos["iss"] == "ms-agentes"
    assert datos["jti"]
    assert datos["exp"] - datos["iat"] <= 300

    import pytest
    with pytest.raises(jwt.InvalidAudienceError):
        jwt.decode(token, PARES["SA-02"].public_key(), algorithms=["EdDSA"], audience="ms-prediccion")
