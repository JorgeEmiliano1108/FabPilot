"""DT-62: el verificador del núcleo exige aud/iss/iat/jti y vida ≤300 s en los tokens de servicio."""
import time

import jwt
from rest_framework.test import APIClient

from tests.claves import PARES


def tk(pyme_id=1, **claims):
    ahora = int(time.time())
    datos = {"sub": "SA-03", "scope": "alertas:crear", "pyme": pyme_id, "exp": ahora + 300,
             "aud": "fabpilot", "iss": "fabpilot", "iat": ahora, "jti": "jti-1234567890abcdef"} | claims
    return jwt.encode(datos, PARES["SA-03"], algorithm="EdDSA", headers={"kid": "SA-03"})


def llamar(token):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return c.post("/api/interno/v1/alertas/", {"maquina_id": 999999, "puntaje": 0.85}, format="json")


def test_token_valido_pasa_la_autenticacion(db, pyme_a):
    # 404 (máquina inexistente) prueba que pasó la autenticación; sin claims sería 401
    assert llamar(tk(pyme_a.pk)).status_code == 404


def test_el_nucleo_rechaza_token_sin_claims_de_control(db, pyme_a):
    token = tk(pyme_a.pk)
    datos = jwt.decode(token, PARES["SA-03"].public_key(), algorithms=["EdDSA"], audience="fabpilot")
    ahora = datos["iat"]
    for cambio in ({"iss": "otro"}, {"aud": "otro"}, {"jti": ""}, {"iat": ahora - 400}):
        d = datos | cambio
        t = jwt.encode(d, PARES["SA-03"], algorithm="EdDSA", headers={"kid": "SA-03"})
        assert llamar(t).status_code == 401
