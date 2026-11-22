"""Uso: python -m simulador --url https://proxy:8443 --dispositivo sim-01 --token-archivo /run/secrets/token --semilla 42 --muestras 20 --degradar-desde 10"""
import argparse
import sys
from uuid import uuid4
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .cliente import contexto_tls, enviar
from .generador import generar, leer_csv


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="simulador")
    p.add_argument("--url", required=True)
    p.add_argument("--dispositivo", required=True)
    p.add_argument("--token-archivo", required=True, help="el token nunca se pasa por argumentos ni se imprime")
    p.add_argument("--semilla", type=int, default=42)
    p.add_argument("--muestras", type=int, default=20)
    p.add_argument("--degradar-desde", type=int)
    p.add_argument("--csv")
    p.add_argument("--ca", help="certificado de la CA del proxy")
    p.add_argument("--inseguro-dev", action="store_true", help="acepta el certificado autofirmado (solo desarrollo)")
    a = p.parse_args(argv)
    token = Path(a.token_archivo).read_text().strip()
    inicio = datetime.now(timezone.utc) - timedelta(minutes=15 * a.muestras)
    lecturas = leer_csv(a.csv) if a.csv else generar(a.semilla, a.muestras, inicio, degradar_desde=a.degradar_desde)
    tls, aceptadas, rechazadas = contexto_tls(a.ca, a.inseguro_dev), 0, 0
    for lectura in lecturas:
        lectura = {**lectura, "uuid_cliente": str(uuid4())}   # DT-68: id del dispositivo, reenvío idempotente
        codigo, _ = enviar(a.url, token, a.dispositivo, lectura, tls)
        aceptadas, rechazadas = aceptadas + (codigo == 201), rechazadas + (codigo != 201)
    print(f"enviadas={aceptadas + rechazadas} aceptadas={aceptadas} rechazadas={rechazadas}")
    return 0 if rechazadas == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
