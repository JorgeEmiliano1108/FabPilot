"""Alta de dispositivos (SA-05). El token se muestra UNA vez; en la base solo queda su hash.
Uso: python -m ms_telemetria.arranque.cli registrar-dispositivo --id sim-01 --pyme 1 --maquina 1"""
import argparse
import secrets

from sqlalchemy import create_engine, insert

from ..adaptadores.salida.tablas import dispositivo
from ..dominio.casos_de_uso import hash_de_token
from .base_de_datos import url_base_de_datos


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("accion", choices=["registrar-dispositivo"])
    p.add_argument("--id", required=True)
    p.add_argument("--pyme", type=int, required=True)
    p.add_argument("--maquina", type=int, required=True)
    a = p.parse_args()
    token = secrets.token_urlsafe(32)
    with create_engine(url_base_de_datos()).begin() as c:
        c.execute(insert(dispositivo).values(id=a.id, pyme_id=a.pyme, maquina_id=a.maquina, token_hash=hash_de_token(token)))
    print(token)


if __name__ == "__main__":
    main()
