"""Pruebas del sustituto local de orjson (PYSEC-2026-4403…4406).

No se prueba contra orjson real: se prueba la superficie que `langgraph-sdk` usa
(loads/dumps, opciones y errores) para que el reemplazo no cambie el comportamiento
del cliente HTTP ni del transporte de eventos.
"""
import datetime as dt
import json
import uuid

import orjson


def test_loads_acepta_str_bytes_bytearray_y_memoryview():
    crudo = b'{"a": 1, "b": [true, null]}'
    esperado = {"a": 1, "b": [True, None]}
    assert orjson.loads(crudo) == esperado
    assert orjson.loads(crudo.decode()) == esperado
    assert orjson.loads(bytearray(crudo)) == esperado
    assert orjson.loads(memoryview(crudo)) == esperado


def test_loads_falla_con_json_invalido():
    try:
        orjson.loads(b"{")
    except orjson.JSONDecodeError:
        pass
    else:  # pragma: no cover - el fallo del test es la señal
        raise AssertionError("debía lanzar JSONDecodeError")


def test_dumps_devuelve_bytes_compactos_y_utf8():
    assert orjson.dumps({"b": 1, "a": "ñ"}) == b'{"b":1,"a":"\xc3\xb1"}'


def test_dumps_ordena_con_opt_sort_keys():
    assert orjson.dumps({"b": 1, "a": 2}, option=orjson.OPT_SORT_KEYS) == b'{"a":2,"b":1}'


def test_dumps_usa_default_para_tipos_desconocidos():
    class Raro:
        pass

    assert orjson.dumps({"x": Raro()}, default=lambda _: "raro") == b'{"x":"raro"}'


def test_dumps_serializa_datetime_uuid_y_dataclass():
    from dataclasses import dataclass

    @dataclass
    class Punto:
        x: int
        y: int

    valor = {
        "cuando": dt.datetime(2026, 12, 10, 9, 30, tzinfo=dt.timezone.utc),
        "id": uuid.UUID("12345678-1234-5678-1234-567812345678"),
        "punto": Punto(1, 2),
    }
    salida = orjson.dumps(valor, option=orjson.OPT_UTC_Z)
    assert json.loads(salida) == {
        "cuando": "2026-12-10T09:30:00Z",
        "id": "12345678-1234-5678-1234-567812345678",
        "punto": {"x": 1, "y": 2},
    }


def test_dumps_acepta_claves_no_texto():
    assert orjson.dumps({1: "uno"}, option=orjson.OPT_NON_STR_KEYS) == b'{"1":"uno"}'


def test_loads_rechaza_nan_e_infinity_como_orjson():
    for crudo in (b'{"x": NaN}', b'{"x": Infinity}', b'[1, -Infinity]'):
        try:
            orjson.loads(crudo)
        except orjson.JSONDecodeError:
            pass
        else:  # pragma: no cover - el fallo del test es la señal
            raise AssertionError(f"debía rechazar {crudo!r}")


def test_opt_strict_integer_rechaza_fuera_de_53_bits():
    try:
        orjson.dumps({"n": 1 << 60}, option=orjson.OPT_STRICT_INTEGER)
    except orjson.JSONEncodeError:
        pass
    else:  # pragma: no cover - el fallo del test es la señal
        raise AssertionError("debía rechazar el entero")
