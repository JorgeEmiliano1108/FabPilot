"""Envía lecturas SOLO a /ingesta/lecturas del proxy (Matriz §2: «el simulador solo llega a la ingesta»)."""
import json
import ssl
import urllib.error
import urllib.request

RUTA = "/ingesta/lecturas"


def contexto_tls(ca: str | None, inseguro: bool) -> ssl.SSLContext:
    if inseguro:  # SOLO desarrollo con certificado autofirmado; nunca en producción
        c = ssl.create_default_context()
        c.check_hostname, c.verify_mode = False, ssl.CERT_NONE
        return c
    return ssl.create_default_context(cafile=ca)


def enviar(url_base: str, token: str, dispositivo: str, lectura: dict, tls: ssl.SSLContext | None = None) -> tuple[int, str]:
    cuerpo = json.dumps({"dispositivo_id": dispositivo, **lectura}).encode()
    peticion = urllib.request.Request(url_base.rstrip("/") + RUTA, data=cuerpo, method="POST",
                                      headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(peticion, context=tls, timeout=10) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()
