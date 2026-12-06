"""Disparo del lote desde el temporizador externo (ADR 0014/0055).

Lo ejecuta una unidad one-shot: ni C-05 ni este módulo llevan un bucle propio. La clave
llega como archivo de secreto y nunca se imprime.
"""
import json
import os
import ssl
import urllib.request
from pathlib import Path


def _contexto_tls():
    """DT-08: la unidad one-shot verifica el certificado del servicio con la CA local."""
    ruta = os.environ.get("CA_CERT_FILE", "/run/secrets/ca.crt")
    return ssl.create_default_context(cafile=ruta) if os.path.exists(ruta) else None


def leer_clave() -> str | None:
    ruta = os.environ.get("LOTE_CLAVE_FILE")
    if ruta:
        return Path(ruta).read_text().strip()
    return os.environ.get("LOTE_CLAVE")


def main() -> None:
    clave = leer_clave()
    if not clave:
        raise SystemExit("Falta LOTE_CLAVE (o LOTE_CLAVE_FILE).")
    url = os.environ.get("URL_PREDICCION", "https://ms-prediccion:8000").rstrip("/") + "/v1/lote"
    peticion = urllib.request.Request(
        url, data=b"{}", method="POST",
        headers={"Content-Type": "application/json", "X-Lote-Clave": clave},
    )
    with urllib.request.urlopen(peticion, timeout=30, context=_contexto_tls()) as respuesta:
        cuerpo = respuesta.read().decode()[:500]
    print(json.dumps({"estado": respuesta.status, "evaluaciones": json.loads(cuerpo).get("evaluaciones", [])[:3]},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
