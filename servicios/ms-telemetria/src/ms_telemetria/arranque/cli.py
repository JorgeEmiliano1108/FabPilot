"""Alta y corte de dispositivos (SA-05). El token se muestra UNA vez; en la base solo queda su hash.
Uso: python -m ms_telemetria.arranque.cli registrar-dispositivo --id sim-01 --pyme 1 --maquina 1
     python -m ms_telemetria.arranque.cli retirar-de-pyme --pyme 1            (incidente, DT-42)
     python -m ms_telemetria.arranque.cli reactivar --pyme 1 --id sim-01 [sim-02 ...]"""
import argparse

from sqlalchemy import create_engine

from ..adaptadores.salida.repositorios import RepositorioDispositivosSQL
from ..dominio.casos_de_uso import RegistrarDispositivo
from .base_de_datos import url_base_de_datos


def main(argumentos: list[str] | None = None, dispositivos=None) -> None:
    p = argparse.ArgumentParser()
    acciones = p.add_subparsers(dest="accion", required=True)
    alta = acciones.add_parser("registrar-dispositivo")
    alta.add_argument("--id", required=True)
    alta.add_argument("--pyme", type=int, required=True)
    alta.add_argument("--maquina", type=int, required=True)
    acciones.add_parser("retirar-de-pyme").add_argument("--pyme", type=int, required=True)
    vuelta = acciones.add_parser("reactivar")
    vuelta.add_argument("--pyme", type=int, required=True)
    vuelta.add_argument("--id", nargs="+", required=True)
    a = p.parse_args(argumentos)

    # DT-80: el mismo puerto que sirve la ingesta; la CLI no conoce la tabla.
    repositorio = dispositivos or RepositorioDispositivosSQL(create_engine(url_base_de_datos()))
    if a.accion == "registrar-dispositivo":
        print(RegistrarDispositivo(repositorio)(a.id, a.pyme, a.maquina))
    elif a.accion == "retirar-de-pyme":
        print(" ".join(repositorio.retirar_de_pyme(a.pyme)))
    else:
        print(" ".join(repositorio.reactivar(a.pyme, a.id)))


if __name__ == "__main__":
    main()
