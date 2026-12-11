"""Sustituto de orjson sobre json (PYSEC-2026-4403…4406).

Lo usa `langgraph-sdk` de forma transitiva. Solo se implementa la superficie observada:
`loads`, `dumps`, `JSONDecodeError` y las constantes de opciones. El objetivo es no
depender de la extensión C vulnerable mientras PyPI no publique una versión corregida.
"""
from __future__ import annotations

import dataclasses
import datetime as _dt
import json
import uuid as _uuid
from decimal import Decimal
from typing import Any, Callable

JSONDecodeError = json.JSONDecodeError
JSONEncodeError = TypeError

# Valores de las opciones públicas de orjson (bits distintos; solo se interpretan las que
# usa el código de la app y las que tienen equivalente directo en `json`).
OPT_APPEND_NEWLINE = 1 << 0
OPT_INDENT_2 = 1 << 1
OPT_NAIVE_UTC = 1 << 2
OPT_NON_STR_KEYS = 1 << 3
OPT_OMIT_MICROSECONDS = 1 << 4
OPT_PASSTHROUGH_DATACLASS = 1 << 5
OPT_PASSTHROUGH_DATETIME = 1 << 6
OPT_PASSTHROUGH_SUBCLASS = 1 << 7
OPT_SERIALIZE_NUMPY = 1 << 9
OPT_SORT_KEYS = 1 << 11
OPT_STRICT_INTEGER = 1 << 12
OPT_UTC_Z = 1 << 13

_MAX_INT53 = (1 << 53) - 1


def _rechaza_constante(nombre: str) -> Any:
    """orjson no acepta NaN, Infinity ni -Infinity: `json` sí, salvo que se le diga."""
    raise JSONDecodeError(f"Invalid JSON constant: {nombre}", nombre, 0)


def loads(data: Any) -> Any:
    """Deserializa JSON desde str, bytes, bytearray o memoryview."""
    if isinstance(data, memoryview):
        data = data.tobytes()
    if isinstance(data, (bytes, bytearray)):
        data = bytes(data).decode("utf-8")
    if not isinstance(data, str):
        raise JSONDecodeError("Input must be str, bytes, bytearray or memoryview", "", 0)
    return json.loads(data, parse_constant=_rechaza_constante)


def _datetime(value: _dt.datetime, option: int) -> str:
    if option & OPT_NAIVE_UTC and value.tzinfo is None:
        value = value.replace(tzinfo=_dt.timezone.utc)
    if option & OPT_OMIT_MICROSECONDS:
        value = value.replace(microsecond=0)
    texto = value.isoformat()
    if option & OPT_UTC_Z and texto.endswith("+00:00"):
        texto = texto[:-6] + "Z"
    return texto


def _predeterminado(option: int, default: Callable[[Any], Any] | None) -> Callable[[Any], Any]:
    def convertir(obj: Any) -> Any:
        if isinstance(obj, _dt.datetime):
            return _datetime(obj, option)
        if isinstance(obj, (_dt.date, _dt.time)):
            return obj.isoformat()
        if isinstance(obj, _uuid.UUID):
            return str(obj)
        if isinstance(obj, Decimal):
            return float(obj) if obj % 1 else int(obj)
        if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
            if option & OPT_PASSTHROUGH_DATACLASS and default is not None:
                return default(obj)
            return dataclasses.asdict(obj)
        if option & OPT_SERIALIZE_NUMPY:
            try:
                import numpy as np  # type: ignore[import-not-found]
            except ImportError:
                np = None
            if np is not None:
                if isinstance(obj, np.ndarray):
                    return obj.tolist()
                if isinstance(obj, np.generic):
                    return obj.item()
        if default is not None:
            return default(obj)
        raise TypeError(f"Type is not JSON serializable: {type(obj).__name__}")

    return convertir


def dumps(obj: Any, default: Callable[[Any], Any] | None = None, option: int = 0) -> bytes:
    """Serializa a bytes UTF-8 con el formato compacto de orjson."""
    if option & OPT_STRICT_INTEGER:
        _revisar_enteros(obj)

    texto = json.dumps(
        obj,
        default=_predeterminado(option, default),
        ensure_ascii=False,
        indent=2 if option & OPT_INDENT_2 else None,
        separators=None if option & OPT_INDENT_2 else (",", ":"),
        sort_keys=bool(option & OPT_SORT_KEYS),
        allow_nan=False,
    )
    if option & OPT_APPEND_NEWLINE:
        texto += "\n"
    return texto.encode("utf-8")


def _revisar_enteros(obj: Any) -> None:
    """OPT_STRICT_INTEGER: rechaza enteros fuera de 53 bits, como orjson."""
    pila = [obj]
    while pila:
        actual = pila.pop()
        if isinstance(actual, bool):
            continue
        if isinstance(actual, int):
            if actual < -_MAX_INT53 or actual > _MAX_INT53:
                raise JSONEncodeError("Integer exceeds 53-bit range")
        elif isinstance(actual, dict):
            pila.extend(actual.keys())
            pila.extend(actual.values())
        elif isinstance(actual, (list, tuple)):
            pila.extend(actual)
