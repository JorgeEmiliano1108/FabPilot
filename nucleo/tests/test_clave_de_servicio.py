"""La clave de un token de servicio es siempre Ed25519 (ADR 0006): una clave de otro tipo falla al cargarla, no al firmar."""
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from nucleo_comun.clave_de_servicio import cargar_clave_ed25519


def _pem(clave) -> str:
    return clave.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()).decode()


def test_carga_una_clave_ed25519():
    assert isinstance(cargar_clave_ed25519(_pem(Ed25519PrivateKey.generate())), Ed25519PrivateKey)


def test_una_clave_de_otro_tipo_se_rechaza_sin_exponerla():
    pem = _pem(ec.generate_private_key(ec.SECP256R1()))
    with pytest.raises(RuntimeError, match="Ed25519") as e:
        cargar_clave_ed25519(pem)
    assert "BEGIN" not in str(e.value)


def test_el_token_de_servicio_lleva_las_reclamaciones_del_adr_0006(monkeypatch):
    """Una sola emisión para los cinco clientes: kid, sub, scope, pyme, aud, iss, iat, exp ≤ 300 s y jti."""
    import jwt
    from nucleo_comun.clave_de_servicio import emitir_token_de_servicio
    privada = Ed25519PrivateKey.generate()
    monkeypatch.setenv("JWT_SA_02_PRIVADA", _pem(privada))
    token = emitir_token_de_servicio("SA-02", "riesgo:leer", pyme=7, audiencia="ms-prediccion")
    assert jwt.get_unverified_header(token) == {"alg": "EdDSA", "typ": "JWT", "kid": "SA-02"}
    datos = jwt.decode(token, privada.public_key(), algorithms=["EdDSA"], audience="ms-prediccion")
    assert (datos["sub"], datos["scope"], datos["pyme"], datos["iss"]) == ("SA-02", "riesgo:leer", 7, "nucleo")
    assert datos["exp"] - datos["iat"] == 300 and len(datos["jti"]) == 32


def test_cada_token_lleva_un_jti_distinto(monkeypatch):
    import jwt
    from nucleo_comun.clave_de_servicio import emitir_token_de_servicio
    monkeypatch.setenv("JWT_SA_06_PRIVADA", _pem(Ed25519PrivateKey.generate()))
    jtis = {jwt.decode(emitir_token_de_servicio("SA-06", "ingesta:extraer", 0, "ms-ingesta"), options={"verify_signature": False})["jti"] for _ in range(5)}
    assert len(jtis) == 5


def test_sin_la_clave_de_la_cuenta_falla_nombrando_la_variable_y_no_la_clave(monkeypatch):
    from nucleo_comun.clave_de_servicio import emitir_token_de_servicio
    monkeypatch.delenv("JWT_SA_03_PRIVADA", raising=False)
    monkeypatch.delenv("JWT_SA_03_PRIVADA_FILE", raising=False)
    with pytest.raises(Exception, match="JWT_SA_03_PRIVADA"):
        emitir_token_de_servicio("SA-03", "x", 1, "ms-telemetria")
