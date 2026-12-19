"""Lectura de configuración por variables de entorno. Un secreto llega como archivo (VAR_FILE, Podman secret)
o, solo en desarrollo y pruebas, como valor directo (VAR). Nunca hay valores por defecto para secretos (RNF-09)."""
import os
from pathlib import Path
from typing import Literal, overload


@overload
def leer(nombre: str, defecto: str, *, obligatorio: bool = False) -> str: ...
@overload
def leer(nombre: str, defecto: None = None, *, obligatorio: Literal[True]) -> str: ...
@overload
def leer(nombre: str, defecto: None = None, *, obligatorio: Literal[False] = False) -> str | None: ...
def leer(nombre: str, defecto: str | None = None, *, obligatorio: bool = False) -> str | None:
    ruta = os.environ.get(f"{nombre}_FILE")
    if ruta:
        return Path(ruta).read_text().strip()
    valor = os.environ.get(nombre, defecto)
    if obligatorio and valor is None:
        raise RuntimeError(f"Falta la variable de entorno {nombre} (o {nombre}_FILE).")
    return valor


def leer_bool(nombre: str, defecto: bool = False) -> bool:
    return str(os.environ.get(nombre, str(defecto))).lower() in {"1", "true", "si", "sí", "yes"}


def leer_int(nombre: str, defecto: int) -> int:
    return int(os.environ.get(nombre, defecto))
