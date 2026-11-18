#!/usr/bin/env python3
"""Genera el código compartido de los servicios desde `libs/` (S2/S3, ADR 0006 v2, ADR 0023, ADR 0024).

Una sola fuente, varias copias. Los servicios no importan los paquetes en ejecución: cada imagen es independiente (decisión D-g
del ADR 0006), así que se copia el código con la cabecera «GENERADO». `--comprobar` falla si una copia se editó a mano, si falta
o si quedó una copia vieja; el CI y `pruebas/ci-local.sh` lo ejecutan en ese modo.

- `libs/seguridad_servicio/` → `seguridad.py`, `config.py`, `token_servicio.py`, `base_de_datos.py` y `tests/claves.py`.
- `libs/observabilidad/` → `observabilidad.py` (núcleo y servicios) y `middleware.py` (servicios).

Uso: infra/scripts/generar-seguridad.py [--comprobar]
"""
import argparse
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
FUENTE = RAIZ / "libs" / "seguridad_servicio" / "seguridad_servicio"
FUENTE_OBSERVABILIDAD = RAIZ / "libs" / "observabilidad" / "observabilidad"
CABECERA = "# GENERADO por infra/scripts/generar-seguridad.py desde libs/seguridad_servicio/. No editar a mano.\n"
CABECERA_OBSERVABILIDAD = "# GENERADO por infra/scripts/generar-seguridad.py desde libs/observabilidad/. No editar a mano.\n"
CABECERAS = (CABECERA, CABECERA_OBSERVABILIDAD)

# Perfil de cada servicio: qué cuentas acepta (ADR 0006 v2), si emite tokens y, si usa base, sus valores por defecto.
SERVICIOS = {
    "ms-telemetria": {"paquete": "ms_telemetria", "emite": False, "entrantes": ("SA-01", "SA-02", "SA-03"),
                      "base_de_datos": {"usuario": "svc_telemetria", "host": "postgres-telemetria", "nombre": "telemetria"}},
    "ms-prediccion": {"paquete": "ms_prediccion", "emite": True, "entrantes": ("SA-02",), "base_de_datos": None},
    "ms-agentes": {"paquete": "ms_agentes", "emite": True, "entrantes": ("SA-01",), "base_de_datos": None},
}


def fuente(nombre: str) -> str:
    return (FUENTE / nombre).read_text()


def fuente_observabilidad(nombre: str) -> str:
    return (FUENTE_OBSERVABILIDAD / nombre).read_text()


def perfil(entrantes: tuple[str, ...]) -> str:
    cuentas = ", ".join(f'"{c}"' for c in entrantes) + ("," if len(entrantes) == 1 else "")
    return f'PERFIL = {{"cuentas_entrantes": ({cuentas})}}\n'


def destinos() -> dict[Path, str]:
    """Ruta de cada archivo generado y su contenido exacto. Se recorre la tabla, no el disco: lo que no está aquí sobra."""
    generados: dict[Path, str] = {}
    for servicio, cfg in SERVICIOS.items():
        src = RAIZ / "servicios" / servicio / "src" / cfg["paquete"]
        seguridad = fuente("verificador.py").replace("from .observabilidad import", "from ..observabilidad import")
        generados[src / "adaptadores" / "entrada" / "seguridad.py"] = CABECERA + seguridad

        config = fuente("config.py")
        if "PERFIL = {}\n" not in config:
            raise SystemExit(f"FALLA  config.py no tiene la marca 'PERFIL = {{}}': no se puede fijar el perfil de {servicio}")
        generados[src / "arranque" / "config.py"] = CABECERA + config.replace("PERFIL = {}\n", perfil(cfg["entrantes"]))

        if cfg["emite"]:
            generados[src / "adaptadores" / "salida" / "token_servicio.py"] = CABECERA + fuente("token_servicio.py")
        if cfg["base_de_datos"]:
            bd = fuente("base_de_datos.py")
            for marca, clave in (("<<usuario>>", "usuario"), ("<<host>>", "host"), ("<<nombre>>", "nombre")):
                bd = bd.replace(f'"{marca}"', repr(cfg["base_de_datos"][clave]))
            generados[src / "arranque" / "base_de_datos.py"] = CABECERA + bd

        generados[RAIZ / "servicios" / servicio / "tests" / "claves.py"] = CABECERA + fuente("pruebas/claves.py")
        generados[src / "adaptadores" / "observabilidad.py"] = CABECERA_OBSERVABILIDAD + fuente_observabilidad("registro.py")
        middleware = fuente_observabilidad("asgi.py").replace("from .registro import", "from ..observabilidad import")
        generados[src / "adaptadores" / "entrada" / "middleware.py"] = CABECERA_OBSERVABILIDAD + middleware

    generados[RAIZ / "nucleo" / "nucleo_comun" / "observabilidad.py"] = CABECERA_OBSERVABILIDAD + fuente_observabilidad("registro.py")
    return generados


def sobrantes(esperados: dict[Path, str]) -> list[Path]:
    """Copias con la cabecera «GENERADO» que ya no corresponden a ningún servicio o archivo de la tabla."""
    extra = []
    for raiz in (RAIZ / "servicios", RAIZ / "nucleo"):
        for ruta in raiz.rglob("*.py"):
            if ruta in esperados:
                continue
            try:
                contenido = ruta.read_text()
            except UnicodeDecodeError:
                continue
            if contenido.startswith(CABECERAS):
                extra.append(ruta)
    return extra


def main() -> int:
    parser = argparse.ArgumentParser(description="Genera el código compartido de los servicios desde libs/ (seguridad y observabilidad).")
    parser.add_argument("--comprobar", action="store_true", help="no escribe: falla si alguna copia no coincide con la fuente")
    args = parser.parse_args()

    generados = destinos()
    if not args.comprobar:
        for ruta, contenido in generados.items():
            ruta.parent.mkdir(parents=True, exist_ok=True)
            ruta.write_text(contenido)
        print(f"generado: {len(generados)} archivo(s) desde libs/")
        return 0

    fallos = 0
    for ruta, contenido in generados.items():
        relativa = ruta.relative_to(RAIZ)
        if not ruta.is_file():
            print(f"FALLA  falta {relativa}; ejecuta infra/scripts/generar-seguridad.py")
            fallos += 1
        elif ruta.read_text() != contenido:
            print(f"FALLA  {relativa} no coincide con la fuente; no se edita a mano: ejecuta infra/scripts/generar-seguridad.py")
            fallos += 1
    for ruta in sobrantes(generados):
        print(f"FALLA  {ruta.relative_to(RAIZ)} es una copia generada que ya no corresponde a ningún servicio")
        fallos += 1

    if fallos:
        print(f"generado: {fallos} fallo(s)")
        return 1
    print(f"generado: todo en orden ({len(generados)} archivo(s) coinciden con libs/)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
