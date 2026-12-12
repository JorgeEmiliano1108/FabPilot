"""Rebanada 09 (ND-04): frescura del pipeline con reloj controlado y C-05/C-06 simulados.

La comprobación mira si el último Puntaje de riesgo procesó las Lecturas activas, no si
/salud responde: un servicio «operativo» que no evalúa es el peor silencio.
"""
from datetime import datetime, timedelta, timezone

from aplicaciones.observacion import frescura
from aplicaciones.observacion.models import EventoDeComponente

AHORA = datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc)


def simulador(monkeypatch, lecturas, puntaje):
    """lecturas: {maquina_id: datetime} o None; puntaje: función (pyme, maquina) → datetime | None."""
    if lecturas is not None:
        monkeypatch.setattr(frescura.cliente_telemetria, "ultimas", lambda pyme_id: lecturas)
    monkeypatch.setattr(frescura.cliente_prediccion, "ultimo_puntaje", puntaje)


def test_pipeline_al_dia_no_deja_evento(pyme_a, maquina_a, monkeypatch):
    simulador(monkeypatch,
              {maquina_a.pk: AHORA - timedelta(minutes=5)},
              lambda pyme, maquina: AHORA - timedelta(minutes=6))
    assert frescura.verificar(ahora=AHORA)["ok"] is True
    assert EventoDeComponente.objects.count() == 0


def test_pipeline_parado_45_min_deja_aviso_sin_datos_de_negocio(pyme_a, maquina_a, monkeypatch):
    simulador(monkeypatch,
              {maquina_a.pk: AHORA - timedelta(minutes=5)},
              lambda pyme, maquina: AHORA - timedelta(minutes=45))
    resultado = frescura.verificar(ahora=AHORA)
    assert resultado["ok"] is False and resultado["atrasadas"] == [(pyme_a.pk, maquina_a.pk)]
    evento, = EventoDeComponente.objects.all()
    assert evento.componente == "Predicción" and evento.nivel == "aviso"
    assert pyme_a.nombre not in evento.mensaje and maquina_a.nombre not in evento.mensaje


def test_evaluacion_sin_alerta_no_es_fallo(pyme_a, maquina_a, monkeypatch):
    """C-05 deja Puntaje aunque no supere el umbral (no crea Alerta): eso es el pipeline sano."""
    simulador(monkeypatch,
              {maquina_a.pk: AHORA - timedelta(minutes=2)},
              lambda pyme, maquina: AHORA - timedelta(minutes=3))
    assert frescura.verificar(ahora=AHORA)["ok"] is True


def test_maquina_muda_no_alarma_por_frescura(pyme_a, maquina_a, monkeypatch):
    """Una Máquina sin Lecturas recientes no evalúa nada nuevo; su puntaje viejo no es un parón del pipeline."""
    simulador(monkeypatch,
              {maquina_a.pk: AHORA - timedelta(days=3)},
              lambda pyme, maquina: AHORA - timedelta(days=3))
    assert frescura.verificar(ahora=AHORA)["ok"] is True


def test_maquina_con_lecturas_y_sin_puntaje_nunca_es_silencio(pyme_a, maquina_a, monkeypatch):
    simulador(monkeypatch,
              {maquina_a.pk: AHORA - timedelta(days=3)},
              lambda pyme, maquina: None)
    resultado = frescura.verificar(ahora=AHORA)
    assert resultado["ok"] is False and resultado["sin_puntaje"] == [(pyme_a.pk, maquina_a.pk)]


def test_sin_lecturas_no_hay_nada_que_verificar(pyme_a, monkeypatch):
    simulador(monkeypatch, {}, lambda pyme, maquina: None)
    assert frescura.verificar(ahora=AHORA)["ok"] is True
    assert EventoDeComponente.objects.count() == 0


def test_no_repite_el_aviso_en_la_misma_hora(pyme_a, maquina_a, monkeypatch):
    """El timer corre cada 15 min: sin deduplicar, un parón llenaría el panel de eventos idénticos."""
    simulador(monkeypatch,
              {maquina_a.pk: AHORA - timedelta(minutes=5)},
              lambda pyme, maquina: AHORA - timedelta(minutes=45))
    frescura.verificar(ahora=AHORA)
    frescura.verificar(ahora=AHORA + timedelta(minutes=15))
    assert EventoDeComponente.objects.count() == 1


def test_el_comando_devuelve_codigo_de_salida_distinto_de_cero_si_no_esta_fresco(pyme_a, maquina_a, monkeypatch):
    from django.core.management import call_command
    from django.core.management.base import CommandError
    import pytest

    simulador(monkeypatch,
              {maquina_a.pk: AHORA - timedelta(minutes=5)},
              lambda pyme, maquina: AHORA - timedelta(minutes=45))
    monkeypatch.setattr(frescura.timezone, "now", lambda: AHORA)
    with pytest.raises(CommandError):
        call_command("verificar_frescura")

    simulador(monkeypatch,
              {maquina_a.pk: AHORA - timedelta(minutes=5)},
              lambda pyme, maquina: AHORA - timedelta(minutes=5))
    call_command("verificar_frescura")  # no lanza: código de salida 0
