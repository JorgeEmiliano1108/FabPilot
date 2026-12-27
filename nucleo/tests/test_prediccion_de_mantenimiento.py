"""ADR 0069: la próxima revisión y el costo aproximado del paro, calculados y comprobables a mano."""
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from aplicaciones.mantenimiento.prediccion import predecir


def falla(dia: date, horas: float) -> tuple[datetime, datetime]:
    inicio = datetime(dia.year, dia.month, dia.day, 8, tzinfo=timezone.utc)
    return inicio, inicio + timedelta(hours=horas)


def caso(**extra):
    datos = dict(fecha_compra=date(2026, 1, 1), fecha_del_plan=date(2026, 6, 30), origen_del_plan="intervalo_por_defecto",
                 ultima_revision=None, fallas=[], costo_hora=None, hoy=date(2026, 5, 1))
    datos.update(extra)
    return predecir(**datos)


def test_sin_fallas_manda_el_plan_desde_la_compra():
    p = caso()
    assert (p.fecha, p.base, p.estado) == (date(2026, 6, 30), "intervalo_por_defecto", "al_dia")


def test_con_tres_fallas_gana_la_fecha_mas_proxima():
    fallas = [falla(date(2026, 2, 1), 2), falla(date(2026, 3, 3), 4), falla(date(2026, 4, 2), 6)]
    p = caso(fallas=fallas)
    assert (p.fecha, p.base) == (date(2026, 5, 2), "fallas")  # cada 30 días desde la del 2 de abril
    assert p.estado == "proximo"


def test_con_dos_fallas_todavia_no_hay_tendencia():
    p = caso(fallas=[falla(date(2026, 2, 1), 2), falla(date(2026, 2, 3), 2)])
    assert p.base == "intervalo_por_defecto"


def test_una_revision_posterior_a_la_ultima_falla_reinicia_la_cuenta():
    fallas = [falla(date(2026, 2, 1), 2), falla(date(2026, 3, 3), 4), falla(date(2026, 4, 2), 6)]
    p = caso(fallas=fallas, ultima_revision=date(2026, 4, 20))
    assert p.fecha == date(2026, 5, 20)


def test_el_costo_es_costo_por_hora_por_la_duracion_mediana():
    fallas = [falla(date(2026, 2, 1), 2), falla(date(2026, 3, 1), 3), falla(date(2026, 4, 1), 10)]
    p = caso(fallas=fallas, costo_hora=Decimal("500.00"))
    assert (p.horas_estimadas, p.costo_estimado, p.faltan) == (Decimal("3.0"), Decimal("1500.00"), [])


def test_una_falla_abierta_no_entra_en_la_duracion():
    inicio, _ = falla(date(2026, 4, 1), 1)
    p = caso(fallas=[falla(date(2026, 2, 1), 2), (inicio, None)], costo_hora=Decimal("100"))
    assert p.costo_estimado == Decimal("200.00")


def test_dice_que_dato_falta_y_no_inventa_cifras():
    p = caso(fecha_compra=None, fecha_del_plan=None)
    assert (p.fecha, p.estado, p.costo_estimado, p.horas_estimadas) == (None, "sin_fecha_de_compra", None, None)
    assert p.faltan == ["fecha_compra", "costo_hora", "paros"]


def test_la_fecha_nunca_es_anterior_a_la_compra():
    p = caso(fecha_compra=date(2026, 4, 1), fecha_del_plan=date(2026, 3, 1))
    assert p.fecha == date(2026, 4, 1) and p.estado == "vencido"
