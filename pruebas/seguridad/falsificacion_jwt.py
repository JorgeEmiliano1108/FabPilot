"""Cliente de la prueba de falsificación de tokens de servicio (ADR 0006 v2, PL-07, hallazgo A-1). Corre DENTRO de un contenedor
desechable de la red de prueba y habla con los tres servicios reales. Firma con las privadas reales (montadas como secretos) y
solo imprime códigos HTTP: nunca claves ni tokens. Salida: una línea OK/FALLA por caso; código 1 si hay algún fallo."""
import base64, hashlib, hmac, json, sys, time, urllib.error, urllib.request
from datetime import datetime, timedelta, timezone

import jwt
from cryptography.hazmat.primitives import serialization

CUENTAS = ("sa01", "sa02", "sa03")
PRIV = {c: serialization.load_pem_private_key(open(f"/claves/{c}.priv", "rb").read(), None) for c in CUENTAS}
PUBLICA_PEM = {c: open(f"/claves/{c}.pub", "rb").read() for c in CUENTAS}
AHORA = datetime.now(timezone.utc)
CONSULTA = f"pyme_id=1&maquina_id=7&desde={(AHORA - timedelta(days=1)).isoformat().replace('+', '%2B')}&hasta={AHORA.isoformat().replace('+', '%2B')}"

# (nombre, url base, método, ruta, cuerpo, cuentas que ese servicio verifica, alcance, estado esperado de un token legítimo)
OBJETIVOS = [
    ("ms-telemetria", "http://falsif-telemetria:8000", "GET", f"/v1/lecturas?{CONSULTA}", None, {"sa01", "sa02", "sa03"}, "lecturas:leer", 200),
    ("ms-prediccion", "http://falsif-prediccion:8000", "GET", "/v1/riesgo?pyme_id=1&maquina_id=7", None, {"sa02"}, "riesgo:leer", 404),
    ("ms-agentes", "http://falsif-agentes:8000", "POST", "/v1/diagnosticos", {"pyme_id": 1, "maquina_id": 7, "alerta_id": 42}, {"sa01"}, "diagnosticos:iniciar", 200),
]
fallos = 0


def llamar(base, metodo, ruta, cuerpo, token):
    pedido = urllib.request.Request(base + ruta, method=metodo, data=None if cuerpo is None else json.dumps(cuerpo).encode(),
                                    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    try:
        return urllib.request.urlopen(pedido, timeout=10).status
    except urllib.error.HTTPError as e:
        return e.code


def b64(d):
    return base64.urlsafe_b64encode(d if isinstance(d, bytes) else json.dumps(d).encode()).rstrip(b"=").decode()


def firmar(clave, sub, kid, scope, alg="EdDSA", exp=300):
    # DT-62: los tokens legítimos llevan aud/iss/iat/jti y vida <= 300 s.
    ahora = int(time.time())
    datos = {"sub": sub, "scope": scope, "pyme": 1, "iat": ahora, "exp": ahora + exp,
             "aud": "fabpilot", "iss": "fabpilot", "jti": f"falsif-{clave}-{sub}-{ahora}"}
    return jwt.encode(datos, PRIV[clave], algorithm=alg, headers={"kid": kid})


def hs256_con_publica(cuenta, sub, scope):
    """Confusión de algoritmo clásica: HS256 usando como secreto el texto de la PÚBLICA, que es de conocimiento común."""
    cab, cuerpo = b64({"alg": "HS256", "typ": "JWT", "kid": sub}), b64({"sub": sub, "scope": scope, "pyme": 1, "exp": int(time.time()) + 300})
    firma = hmac.new(PUBLICA_PEM[cuenta], f"{cab}.{cuerpo}".encode(), hashlib.sha256).digest()
    return f"{cab}.{cuerpo}.{b64(firma)}"


def sin_firma(sub, scope):
    return f"{b64({'alg': 'none', 'typ': 'JWT', 'kid': sub})}.{b64({'sub': sub, 'scope': scope, 'pyme': 1, 'exp': int(time.time()) + 300})}."


def comprobar(descripcion, obtenido, esperado):
    global fallos
    if obtenido == esperado:
        print(f"OK     {descripcion}: {obtenido}")
    else:
        fallos += 1
        print(f"FALLA  {descripcion}: {obtenido} (se esperaba {esperado})")


def esperar(base):
    for _ in range(60):
        try:
            if urllib.request.urlopen(base + "/v1/salud", timeout=2).status == 200:
                return True
        except Exception:
            time.sleep(1)
    return False


for nombre, base, metodo, ruta, cuerpo, acepta, scope, legitimo in OBJETIVOS:
    if not esperar(base):
        fallos += 1; print(f"FALLA  {nombre}: no respondió a /v1/salud en 60 s"); continue
    for firmante in CUENTAS:                      # privada con la que se firma
        for sub in CUENTAS:                       # cuenta que el token dice ser
            for kid in sorted({sub, firmante}):   # kid honesto (= sub) o el de quien firma
                esperado = legitimo if (firmante == sub == kid and sub in acepta) else 401
                tipo = "legítimo" if firmante == sub == kid else "FALSIFICADO"
                comprobar(f"{nombre}: {tipo}, firma {firmante.upper()}, sub {sub.upper()}, kid {kid.upper()}",
                          llamar(base, metodo, ruta, cuerpo, firmar(firmante, sub.upper().replace("SA", "SA-"), kid.upper().replace("SA", "SA-"), scope)), esperado)
    for sub in sorted(acepta):
        cuenta = sub.upper().replace("SA", "SA-")
        comprobar(f"{nombre}: {cuenta} con HS256 y la pública como secreto", llamar(base, metodo, ruta, cuerpo, hs256_con_publica(sub, cuenta, scope)), 401)
        comprobar(f"{nombre}: {cuenta} sin firma (alg none)", llamar(base, metodo, ruta, cuerpo, sin_firma(cuenta, scope)), 401)
        comprobar(f"{nombre}: {cuenta} vencido", llamar(base, metodo, ruta, cuerpo, firmar(sub, cuenta, cuenta, scope, exp=-10)), 401)

print("falsificación: todo en orden" if fallos == 0 else f"falsificación: {fallos} fallo(s)")
sys.exit(1 if fallos else 0)
