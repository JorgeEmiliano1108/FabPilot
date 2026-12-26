"""P-U09 (RF-19) · Mantenimiento por riesgo y fecha: el servicio sugiere fechas, el comando escribe Notificaciones.

El «Nivel de riesgo» (CONTEXTO.md) deriva de la última Alerta; no es probabilidad de falla.
"""
from datetime import date, datetime, timedelta
from decimal import Decimal
from datetime import timezone as utc

from aplicaciones.alertas.models import Alerta
from aplicaciones.paros.models import Paro
from nucleo_comun.roles import Rol


def test_riesgo_alto_usa_la_mitad_del_intervalo_desde_la_compra(db, pyme_a, maquina_a):
    from aplicaciones.mantenimiento.servicio import ServicioDeMantenimiento

    fecha_compra = date(2026, 1, 1)
    maquina_a.fecha_compra = fecha_compra
    maquina_a.save(update_fields=["fecha_compra"])
    Alerta.objects.create(pyme=pyme_a, maquina=maquina_a, puntaje=Decimal("0.95"), umbral=maquina_a.umbral)

    sugerencias = ServicioDeMantenimiento().notificacionesPara(maquina_a, ahora=date(2026, 6, 1))

    assert len(sugerencias) == 1
    assert sugerencias[0].fecha_sugerida == fecha_compra + timedelta(days=90)


def test_riesgo_medio_usa_tres_cuartos_del_intervalo(db, pyme_a, maquina_a):
    from aplicaciones.mantenimiento.servicio import ServicioDeMantenimiento

    fecha_compra = date(2026, 1, 1)
    maquina_a.fecha_compra = fecha_compra
    maquina_a.save(update_fields=["fecha_compra"])
    Alerta.objects.create(pyme=pyme_a, maquina=maquina_a, puntaje=Decimal("0.60"), umbral=maquina_a.umbral)

    sugerencias = ServicioDeMantenimiento().notificacionesPara(maquina_a, ahora=date(2026, 6, 1))

    assert len(sugerencias) == 1
    assert sugerencias[0].fecha_sugerida == fecha_compra + timedelta(days=135)


def test_sin_alerta_o_con_riesgo_bajo_usa_el_intervalo_completo(db, pyme_a, maquina_a):
    from aplicaciones.mantenimiento.servicio import ServicioDeMantenimiento

    fecha_compra = date(2026, 1, 1)
    maquina_a.fecha_compra = fecha_compra
    maquina_a.save(update_fields=["fecha_compra"])

    sin_alerta = ServicioDeMantenimiento().notificacionesPara(maquina_a, ahora=date(2026, 7, 1))
    assert len(sin_alerta) == 1
    assert sin_alerta[0].fecha_sugerida == fecha_compra + timedelta(days=180)

    Alerta.objects.create(pyme=pyme_a, maquina=maquina_a, puntaje=Decimal("0.50"), umbral=maquina_a.umbral)
    con_riesgo_bajo = ServicioDeMantenimiento().notificacionesPara(maquina_a, ahora=date(2026, 7, 1))
    assert con_riesgo_bajo[0].fecha_sugerida == fecha_compra + timedelta(days=180)


def test_sin_fecha_de_compra_no_hay_sugerencia(db, maquina_a):
    from aplicaciones.mantenimiento.servicio import ServicioDeMantenimiento

    assert maquina_a.fecha_compra is None
    assert ServicioDeMantenimiento().notificacionesPara(maquina_a, ahora=date(2026, 7, 1)) == []


def test_antes_de_la_fecha_sugerida_no_hay_sugerencia(db, maquina_a):
    from aplicaciones.mantenimiento.servicio import ServicioDeMantenimiento

    maquina_a.fecha_compra = date(2026, 1, 1)
    maquina_a.save(update_fields=["fecha_compra"])

    assert ServicioDeMantenimiento().notificacionesPara(maquina_a, ahora=date(2026, 6, 1)) == []


def test_la_base_es_el_fin_del_ultimo_paro_planificado_no_el_de_la_compra(db, pyme_a, maquina_a, crear_usuario):
    from aplicaciones.mantenimiento.servicio import ServicioDeMantenimiento

    maquina_a.fecha_compra = date(2026, 1, 1)
    maquina_a.save(update_fields=["fecha_compra"])
    usuario = crear_usuario(Rol.TECNICO, pyme_a)
    for fin, tipo in [(date(2026, 3, 1), Paro.Tipo.PLANIFICADO),
                      (date(2026, 5, 1), Paro.Tipo.PLANIFICADO),
                      (date(2026, 7, 1), Paro.Tipo.NO_PLANIFICADO)]:
        Paro.objects.create(
            pyme=pyme_a, maquina=maquina_a, tipo=tipo, causa="Revisión",
            inicio=datetime(2026, 3, 1, 8, 0, tzinfo=utc.utc),
            fin=datetime(fin.year, fin.month, fin.day, 12, 0, tzinfo=utc.utc),
            captured_at=datetime(2026, 3, 1, 8, 0, tzinfo=utc.utc), registrado_por=usuario,
        )

    sugerencias = ServicioDeMantenimiento().notificacionesPara(maquina_a, ahora=date(2026, 11, 1))

    assert len(sugerencias) == 1
    assert sugerencias[0].fecha_sugerida == date(2026, 5, 1) + timedelta(days=180)


def test_el_intervalo_se_configura_por_entorno(db, maquina_a, monkeypatch):
    from aplicaciones.mantenimiento.servicio import ServicioDeMantenimiento

    monkeypatch.setenv("INTERVALO_MANTENIMIENTO_DIAS", "30")
    maquina_a.fecha_compra = date(2026, 1, 1)
    maquina_a.save(update_fields=["fecha_compra"])

    sugerencias = ServicioDeMantenimiento().notificacionesPara(maquina_a, ahora=date(2026, 2, 1))

    assert sugerencias[0].fecha_sugerida == date(2026, 1, 31)


def test_el_nivel_viene_de_la_ultima_alerta_no_de_la_primera(db, pyme_a, maquina_a):
    from aplicaciones.mantenimiento.servicio import ServicioDeMantenimiento

    fecha_compra = date(2026, 1, 1)
    maquina_a.fecha_compra = fecha_compra
    maquina_a.save(update_fields=["fecha_compra"])
    antigua = Alerta.objects.create(pyme=pyme_a, maquina=maquina_a, puntaje=Decimal("0.95"), umbral=maquina_a.umbral)
    reciente = Alerta.objects.create(pyme=pyme_a, maquina=maquina_a, puntaje=Decimal("0.50"), umbral=maquina_a.umbral)
    Alerta.objects.de(pyme_a).filter(pk=antigua.pk).update(creada_en=datetime(2026, 1, 2, tzinfo=utc.utc))
    Alerta.objects.de(pyme_a).filter(pk=reciente.pk).update(creada_en=datetime(2026, 6, 1, tzinfo=utc.utc))

    sugerencias = ServicioDeMantenimiento().notificacionesPara(maquina_a, ahora=date(2026, 7, 1))

    assert sugerencias[0].fecha_sugerida == fecha_compra + timedelta(days=180)


def test_el_comando_es_idempotente_y_respeta_la_pyme_de_cada_maquina(
    db, pyme_a, pyme_b, maquina_a, maquina_b
):
    from django.core.management import call_command

    from aplicaciones.notificaciones.models import Notificacion

    for maquina in (maquina_a, maquina_b):
        maquina.fecha_compra = date(2020, 1, 1)
        maquina.save(update_fields=["fecha_compra"])

    call_command("generar_notificaciones_mantenimiento")
    assert Notificacion.objects.de(pyme_a).count() == 1
    assert Notificacion.objects.de(pyme_b).count() == 1
    propia = Notificacion.objects.de(pyme_a).get()
    ajena = Notificacion.objects.de(pyme_b).get()
    assert propia.pyme == pyme_a and ajena.pyme == pyme_b
    assert propia.tipo == "mantenimiento" and propia.leida is False
    assert "pyme" not in (propia.titulo + propia.cuerpo).lower()
    assert ajena.pk != propia.pk

    call_command("generar_notificaciones_mantenimiento")
    assert Notificacion.objects.de(pyme_a).count() == 1
    assert Notificacion.objects.de(pyme_b).count() == 1


def test_una_notificacion_leida_no_bloquea_la_siguiente_sugerencia(db, pyme_a, maquina_a):
    from django.core.management import call_command

    from aplicaciones.notificaciones.models import Notificacion

    maquina_a.fecha_compra = date(2020, 1, 1)
    maquina_a.save(update_fields=["fecha_compra"])
    call_command("generar_notificaciones_mantenimiento")
    Notificacion.objects.de(pyme_a).update(leida=True)

    call_command("generar_notificaciones_mantenimiento")

    assert Notificacion.objects.de(pyme_a).count() == 2


def test_sin_lecturas_el_plan_no_afirma_un_riesgo_bajo(db, maquina_a, pyme_a, crear_usuario, cliente_de):
    """ADR 0062: ausencia de datos no es riesgo bajo."""
    maquina_a.fecha_compra = date(2026, 1, 1)
    maquina_a.save(update_fields=["fecha_compra"])

    r = cliente_de(crear_usuario(Rol.TECNICO, pyme_a)).get(f"/api/v1/maquinas/{maquina_a.pk}/plan-de-mantenimiento/")

    assert r.status_code == 200, r.content
    assert r.json()["nivel_de_riesgo"] == "sin_dato"
