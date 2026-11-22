"""DT-25 / ADR 0013 / TL-6: la validación es TEMPORAL — un pico aislado no cruza; una rampa sostenida sí."""
from datetime import datetime, timedelta, timezone

from ms_prediccion.dominio.linea_base import es_atipico_sostenido, particion_temporal

AHORA = datetime(2026, 11, 20, tzinfo=timezone.utc)


def test_la_particion_entrena_antes_y_valida_despues():
    puntos = [(AHORA + timedelta(days=i), float(i)) for i in range(10)]
    tren, valida = particion_temporal(puntos, corte=AHORA + timedelta(days=7))
    assert len(tren) == 7 and len(valida) == 3
    assert max(t for t, _ in tren) < min(t for t, _ in valida)


def test_un_pico_aislado_no_es_atipico_sostenido():
    # El pico cae en la última ventana: `any` lo aceptaría, `all` exige las 3 ventanas.
    valores = [1.0] * 10 + [1.0, 1.0, 9.0]
    assert not es_atipico_sostenido(valores, umbral=5.0, ventanas=3)


def test_una_rampa_sostenida_si_es_atipica():
    valores = [1.0] * 10 + [6.0, 7.0, 8.0]
    assert es_atipico_sostenido(valores, umbral=5.0, ventanas=3)
