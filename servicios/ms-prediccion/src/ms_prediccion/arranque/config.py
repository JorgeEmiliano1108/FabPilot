import os
from pathlib import Path


def leer(nombre: str, defecto: str | None = None, *, obligatorio: bool = False) -> str | None:
    ruta = os.environ.get(f"{nombre}_FILE")
    valor = Path(ruta).read_text().strip() if ruta else os.environ.get(nombre, defecto)
    if obligatorio and valor is None:
        raise RuntimeError(f"Falta la variable de entorno {nombre} (o {nombre}_FILE).")
    return valor


def claves_de_servicio() -> dict[str, str]:
    """Cuentas que pueden llamar a C-05: SA-02 (T-02). Ver ARQUITECTURA.md, I-3 e I-10."""
    return {c: v for c in ("SA-02",) if (v := leer(f"CLAVE_{c.replace('-', '_')}"))}
