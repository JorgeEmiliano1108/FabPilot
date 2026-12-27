"""RF-10 / P-U05: los indicadores del tablero coinciden con un cálculo manual (DESIGN P6).

El cálculo de referencia se hace aquí a mano sobre datos sembrados, sin llamar a `calcular_tablero`.
"""
import calendar
from datetime import timedelta

from django.utils import timezone

from aplicaciones.paros.models import Paro
from nucleo_comun.roles import Rol

URL = "/api/v1/tablero/"


def crear_paro(pyme, maquina, usuario, horas, tipo=Paro.Tipo.NO_PLANIFICADO, dias=0):
    inicio = timezone.now() + timedelta(days=dias) - timedelta(hours=horas)
    return Paro.objects.sin_filtro_de_pyme().create(
        pyme=pyme, maquina=maquina, inicio=inicio, fin=inicio + timedelta(hours=horas),
        tipo=tipo, causa="Prueba", captured_at=inicio, registrado_por=usuario,
    )


def test_los_indicadores_coinciden_con_el_calculo_manual(crear_usuario, cliente_de, pyme_a, maquina_a):
    u = crear_usuario(Rol.TECNICO, pyme_a)
    crear_paro(pyme_a, maquina_a, u, 3)
    crear_paro(pyme_a, maquina_a, u, 4, tipo=Paro.Tipo.PLANIFICADO)

    datos = cliente_de(u).get(URL).json()

    ahora = timezone.now()
    horas_mes = calendar.monthrange(ahora.year, ahora.month)[1] * 24
    no_plan = 3.0
    assert datos["sin_datos"] is False
    assert datos["horas_paro_no_planificado"] == round(no_plan, 2)
    assert datos["mttr_horas"] == round(no_plan / 1, 2)
    assert datos["disponibilidad_pct"] == round((horas_mes - no_plan) * 100 / horas_mes, 1)
    assert datos["mtbf_horas"] == round((horas_mes - no_plan) / 1, 1)


def test_sin_datos_devuelve_null_no_ceros(crear_usuario, cliente_de, pyme_a):
    datos = cliente_de(crear_usuario(Rol.TECNICO, pyme_a)).get(URL).json()
    assert datos["sin_datos"] is True
    assert datos["horas_paro_no_planificado"] is None
    assert datos["disponibilidad_pct"] is None
    assert datos["tendencia"] == []


def test_un_filtro_de_maquina_ajena_es_404(crear_usuario, cliente_de, pyme_a, maquina_b):
    r = cliente_de(crear_usuario(Rol.TECNICO, pyme_a)).get(f"{URL}?maquina={maquina_b.pk}")
    assert r.status_code == 404


def test_un_mes_invalido_usa_el_actual_en_lugar_de_fallar(crear_usuario, cliente_de, pyme_a):
    r = cliente_de(crear_usuario(Rol.TECNICO, pyme_a)).get(f"{URL}?mes=no-es-un-mes")
    assert r.status_code == 200 and "mes" in r.json()


def test_el_costo_de_los_paros_no_planeados_usa_el_costo_de_cada_maquina(crear_usuario, cliente_de, pyme_a, maquina_a):
    """ADR 0069: 3 h a 800 = 2,400; el paro planeado no cuenta y lo que no tiene costo se declara."""
    from aplicaciones.activos.models import Maquina

    u = crear_usuario(Rol.TECNICO, pyme_a)
    maquina_a.costo_hora_paro = 800
    maquina_a.save()
    sin_costo = Maquina.objects.create(pyme=pyme_a, nombre="Sin costo", umbral="0.70")
    crear_paro(pyme_a, maquina_a, u, 3)
    crear_paro(pyme_a, maquina_a, u, 4, tipo=Paro.Tipo.PLANIFICADO)
    crear_paro(pyme_a, sin_costo, u, 2)

    datos = cliente_de(u).get(URL).json()

    assert datos["costo_paros"] == 2400.0
    assert datos["paros_sin_costo"] == 1


def test_sin_costo_anotado_el_tablero_no_inventa_un_cero(crear_usuario, cliente_de, pyme_a, maquina_a):
    u = crear_usuario(Rol.TECNICO, pyme_a)
    crear_paro(pyme_a, maquina_a, u, 3)

    datos = cliente_de(u).get(URL).json()

    assert datos["costo_paros"] is None
    assert datos["paros_sin_costo"] == 1
