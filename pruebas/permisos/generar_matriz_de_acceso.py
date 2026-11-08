#!/usr/bin/env python3
"""Genera nucleo/tests/matriz_de_acceso.py desde la Matriz §6.1 (roles humanos y acciones) (PL-14a; DT-36; RNF-03; P-S10).

La imagen del núcleo no incluye docs/, así que las pruebas no pueden leer la Matriz; leen este archivo generado. Para que la copia no se
separe de la fuente, `--comprobar` regenera en memoria y falla si el archivo versionado es distinto. Solo usa la biblioteca estándar.
Uso: pruebas/permisos/generar_matriz_de_acceso.py [--comprobar]     (MATRIZ y DESTINO existen solo para probar la propia comprobación)
"""
import os
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
MATRIZ = Path(os.environ.get("MATRIZ", RAIZ / "docs/MATRIZ_TRAZABILIDAD.md"))
DESTINO = Path(os.environ.get("DESTINO", RAIZ / "nucleo/tests/matriz_de_acceso.py"))


def leer_tabla(texto: str):
    lineas = texto.splitlines()
    inicio = next((i for i, l in enumerate(lineas) if l.startswith("### 6.1.")), None)
    if inicio is None:
        raise SystemExit("FALLA: no se encontró la sección «### 6.1.» en la Matriz")
    filas = []
    for l in lineas[inicio + 1:]:
        if l.startswith("#"):
            break
        if l.startswith("|"):
            filas.append([c.strip() for c in l.strip().strip("|").split("|")])
    if len(filas) < 3:
        raise SystemExit("FALLA: la tabla de §6.1 está vacía o cambió de formato")
    cabecera, filas = filas[0], filas[2:]            # filas[1] es la línea separadora
    roles = []
    for c in cabecera[1:]:
        m = re.match(r"(R-0\d)\b", c)
        if not m:
            raise SystemExit(f"FALLA: columna de rol no reconocida: {c!r}")
        roles.append(m.group(1))
    acciones = {}
    for f in filas:
        if len(f) != len(roles) + 1:
            raise SystemExit(f"FALLA: la fila {f[0]!r} no tiene {len(roles)} columnas de rol")
        valores = f[1:]
        if any(v not in ("Sí", "No") for v in valores):
            raise SystemExit(f"FALLA: la fila {f[0]!r} tiene un valor distinto de «Sí» o «No»: {valores}")
        acciones[f[0]] = frozenset(r for r, v in zip(roles, valores) if v == "Sí")
    return roles, acciones


def generar() -> str:
    roles, acciones = leer_tabla(MATRIZ.read_text(encoding="utf-8"))
    cuerpo = "".join(f"    {a!r}: frozenset({sorted(rs)!r}),\n" for a, rs in acciones.items())
    return ('"""GENERADO por pruebas/permisos/generar_matriz_de_acceso.py desde docs/MATRIZ_TRAZABILIDAD.md §6.1. No editar a mano:\n'
            'si cambia la Matriz, se regenera, y `--comprobar` falla mientras los dos no coincidan."""\n\n'
            f"ROLES = {tuple(roles)!r}\n\n# Acción de §6.1 -> roles que pueden hacerla.\nACCIONES = {{\n{cuerpo}}}\n")


if __name__ == "__main__":
    nuevo = generar()
    if "--comprobar" in sys.argv:
        actual = DESTINO.read_text(encoding="utf-8") if DESTINO.exists() else None
        if actual == nuevo:
            print(f"OK     {DESTINO.name} coincide con la Matriz §6.1 ({nuevo.count('frozenset(')} acciones)")
            sys.exit(0)
        print(f"FALLA  {DESTINO} {'no existe' if actual is None else 'no coincide con la Matriz §6.1'}: ejecuta pruebas/permisos/generar_matriz_de_acceso.py")
        sys.exit(1)
    DESTINO.write_text(nuevo, encoding="utf-8")
    print(f"generado {DESTINO.relative_to(RAIZ) if DESTINO.is_relative_to(RAIZ) else DESTINO}")
