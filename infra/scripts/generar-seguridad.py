#!/usr/bin/env python3
"""Genera el código de seguridad de cada servicio desde `libs/seguridad_servicio/` (S2, ADR 0006 v2).

Una sola fuente, tres copias. Los servicios no importan el paquete en ejecución: cada imagen es independiente (decisión D-g del
ADR 0006), así que se copia el código con la cabecera «GENERADO». `--comprobar` falla si una copia se editó a mano, si falta o si
quedó una copia vieja; el CI y `pruebas/ci-local.sh` lo ejecutan en ese modo.

Uso: infra/scripts/generar-seguridad.py [--comprobar]
"""
import argparse
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
FUENTE = RAIZ / "libs" / "seguridad_servicio" / "seguridad_servicio"
CABECERA = "# GENERADO por infra/scripts/generar-seguridad.py desde libs/seguridad_servicio/. No editar a mano.\n"

# Perfil de cada servicio: qué cuentas acepta (ADR 0006 v2), si emite tokens y, si usa base, sus valores por defecto.
SERVICIOS = {
    "ms-telemetria": {"paquete": "ms_telemetria", "emite": False, "arquitectura": True, "entrantes": ("SA-01", "SA-02", "SA-03"),
                      "base_de_datos": {"usuario": "svc_telemetria", "host": "postgres-telemetria", "nombre": "telemetria"}},
    "ms-prediccion": {"paquete": "ms_prediccion", "emite": True, "arquitectura": True, "falsos_de_contrato": True, "entrantes": ("SA-02",), "base_de_datos": None},
    # SA-01 inicia diagnósticos; SA-02 conversa (ADR 0052). Cada ruta comprueba cuál puede.
    "ms-agentes": {"paquete": "ms_agentes", "emite": True, "arquitectura": True, "falsos_de_contrato": True, "entrantes": ("SA-01", "SA-02"), "base_de_datos": None},
    "ms-conocimiento": {"paquete": "ms_conocimiento", "emite": False, "entrantes": ("SA-02",), "base_de_datos": None},
    "ms-ingesta": {"paquete": "ms_ingesta", "emite": False, "entrantes": ("SA-06",), "base_de_datos": None},
}


def fuente(nombre: str) -> str:
    return (FUENTE / nombre).read_text()


def perfil(entrantes: tuple[str, ...]) -> str:
    cuentas = ", ".join(f'"{c}"' for c in entrantes) + ("," if len(entrantes) == 1 else "")
    return f'PERFIL = {{"cuentas_entrantes": ({cuentas})}}\n'


def destinos() -> dict[Path, str]:
    """Ruta de cada archivo generado y su contenido exacto. Se recorre la tabla, no el disco: lo que no está aquí sobra."""
    generados: dict[Path, str] = {}
    for servicio, cfg in SERVICIOS.items():
        src = RAIZ / "servicios" / servicio / "src" / cfg["paquete"]
        verificador = fuente("verificador.py").replace("from .correlacion import", "from ...correlacion import")
        generados[src / "adaptadores" / "entrada" / "seguridad.py"] = CABECERA + verificador
        generados[src / "correlacion.py"] = CABECERA + fuente("correlacion.py")
        generados[src / "formato.py"] = CABECERA + fuente("formato.py")
        generados[src / "pem.py"] = CABECERA + fuente("pem.py")

        config = fuente("config.py")
        if "PERFIL = {}\n" not in config:
            raise SystemExit(f"FALLA  config.py no tiene la marca 'PERFIL = {{}}': no se puede fijar el perfil de {servicio}")
        generados[src / "arranque" / "config.py"] = CABECERA + config.replace("PERFIL = {}\n", perfil(cfg["entrantes"])) \
            .replace("from .pem import", "from ..pem import")

        if cfg["emite"]:
            generados[src / "adaptadores" / "salida" / "token_servicio.py"] = CABECERA + fuente("token_servicio.py")
        if cfg["base_de_datos"]:
            bd = fuente("base_de_datos.py")
            for marca, clave in (("<<usuario>>", "usuario"), ("<<host>>", "host"), ("<<nombre>>", "nombre")):
                bd = bd.replace(f'"{marca}"', repr(cfg["base_de_datos"][clave]))
            generados[src / "arranque" / "base_de_datos.py"] = CABECERA + bd

        # DT-62: cada servicio exige `aud` igual a su propio nombre; sus pruebas deben emitir con esa audiencia.
        claves = fuente("pruebas/claves.py").replace('AUDIENCIA = "fabpilot"', f'AUDIENCIA = "{servicio}"')
        generados[RAIZ / "servicios" / servicio / "tests" / "claves.py"] = CABECERA + claves

        # DT-76: la prueba de arquitectura (P-U06) es la misma en los servicios con dominio; solo cambia el paquete.
        if cfg.get("arquitectura"):
            plantilla = fuente("pruebas/arquitectura_plantilla.py").replace("<<paquete>>", cfg["paquete"])
            generados[RAIZ / "servicios" / servicio / "tests" / "unidad" / "test_arquitectura.py"] = CABECERA + plantilla
        # DT-30: los falsos de contrato de los servicios que llaman a otros se verifican contra docs/contratos/ con el mismo verificador.
        if cfg.get("falsos_de_contrato"):
            generados[RAIZ / "servicios" / servicio / "tests" / "contrato_openapi.py"] = CABECERA + fuente("pruebas/contrato_openapi.py")
    # LLM01: la misma regla de saneo en quien extrae (C-11) y en quien guarda (C-10 y C-03).
    for ruta in ("servicios/ms-ingesta/src/ms_ingesta/dominio", "servicios/ms-conocimiento/src/ms_conocimiento/dominio",
                 "nucleo/nucleo_comun"):
        generados[RAIZ / ruta / "saneo.py"] = CABECERA + fuente("saneo.py")
    # DT-124: C-03 verifica su doble de C-10 contra el contrato publicado.
    generados[RAIZ / "nucleo" / "tests" / "contrato_openapi.py"] = CABECERA + fuente("pruebas/contrato_openapi.py")
    generados[RAIZ / "nucleo" / "nucleo_comun" / "pem.py"] = CABECERA + fuente("pem.py")
    return generados


def sobrantes(esperados: dict[Path, str]) -> list[Path]:
    """Copias con la cabecera «GENERADO» que ya no corresponden a ningún servicio o archivo de la tabla."""
    extra = []
    for ruta in (RAIZ / "servicios").rglob("*.py"):
        # Los entornos virtuales locales no son código del repo: pueden contener
        # archivos con codificaciones ajenas a UTF-8 (p. ej. fixtures de joblib).
        if any(parte.startswith(".") or parte == "__pycache__" for parte in ruta.parts):
            continue
        if ruta in esperados:
            continue
        if ruta.read_text().startswith(CABECERA):
            extra.append(ruta)
    return extra


def main() -> int:
    parser = argparse.ArgumentParser(description="Genera el código de seguridad de los servicios desde libs/seguridad_servicio/.")
    parser.add_argument("--comprobar", action="store_true", help="no escribe: falla si alguna copia no coincide con la fuente")
    args = parser.parse_args()

    generados = destinos()
    if not args.comprobar:
        for ruta, contenido in generados.items():
            ruta.parent.mkdir(parents=True, exist_ok=True)
            ruta.write_text(contenido)
        print(f"generado: {len(generados)} archivo(s) desde libs/seguridad_servicio/")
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
    print(f"generado: todo en orden ({len(generados)} archivo(s) coinciden con libs/seguridad_servicio/)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
