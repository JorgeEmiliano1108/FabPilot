"""Contrato de RepositorioLecturas (TL-2): guardar y leer devuelve lo mismo, con aislamiento por PYME y máquina."""
from datetime import timedelta

from ms_telemetria.dominio.modelos import Dispositivo
from tests.contrato.conftest import lectura_entrante

SIM_01 = Dispositivo(id="sim-01", pyme_id=1, maquina_id=7)
SIM_02 = Dispositivo(id="sim-02", pyme_id=2, maquina_id=9)
HORA = timedelta(hours=1)


def test_guardar_devuelve_la_lectura_con_los_datos_del_dispositivo_y_los_recibidos(fabrica, ahora):
    repo = fabrica.lecturas(SIM_01)
    guardada = repo.guardar(SIM_01, lectura_entrante(SIM_01, ahora, vibracion_mm_s=7.8, temperatura_c=61.5))
    assert (guardada.dispositivo_id, guardada.pyme_id, guardada.maquina_id) == ("sim-01", 1, 7)
    assert guardada.marca_de_tiempo == ahora and guardada.valores == {"vibracion_mm_s": 7.8, "temperatura_c": 61.5}


def test_cada_lectura_guardada_recibe_un_id_distinto(fabrica, ahora):
    repo = fabrica.lecturas(SIM_01)
    a, b = (repo.guardar(SIM_01, lectura_entrante(SIM_01, ahora + timedelta(seconds=n))) for n in range(2))
    assert a.id != b.id


def test_una_maquina_no_guarda_dos_lecturas_del_mismo_instante(fabrica, ahora):
    """DT-68: el segundo guardado devuelve la primera, sin tocarla."""
    repo = fabrica.lecturas(SIM_01)
    primera = repo.guardar(SIM_01, lectura_entrante(SIM_01, ahora, vibracion_mm_s=7.8))
    segunda = repo.guardar(SIM_01, lectura_entrante(SIM_01, ahora, vibracion_mm_s=99.0))
    assert segunda == primera
    assert repo.listar(1, 7, ahora - HORA, ahora + HORA, 10) == [primera]


def test_otra_maquina_puede_tener_una_lectura_del_mismo_instante(fabrica, ahora):
    repo = fabrica.lecturas(SIM_01, SIM_02)
    a = repo.guardar(SIM_01, lectura_entrante(SIM_01, ahora))
    b = repo.guardar(SIM_02, lectura_entrante(SIM_02, ahora))
    assert a.id != b.id


def test_lo_guardado_se_lee_igual(fabrica, ahora):
    repo = fabrica.lecturas(SIM_01)
    guardada = repo.guardar(SIM_01, lectura_entrante(SIM_01, ahora))
    assert repo.listar(1, 7, ahora - HORA, ahora + HORA, 10) == [guardada]


def test_listar_sin_lecturas_devuelve_una_lista_vacia(fabrica, ahora):
    assert fabrica.lecturas(SIM_01).listar(1, 7, ahora - HORA, ahora + HORA, 10) == []


def test_listar_solo_devuelve_las_de_la_pyme_y_la_maquina_pedidas(fabrica, ahora):
    repo = fabrica.lecturas(SIM_01, SIM_02)
    propia = repo.guardar(SIM_01, lectura_entrante(SIM_01, ahora))
    repo.guardar(SIM_02, lectura_entrante(SIM_02, ahora))
    assert repo.listar(1, 7, ahora - HORA, ahora + HORA, 10) == [propia]
    assert repo.listar(2, 7, ahora - HORA, ahora + HORA, 10) == []  # PYME ajena con la máquina de otra (RF-02)
    assert repo.listar(1, 9, ahora - HORA, ahora + HORA, 10) == []


def test_la_ventana_incluye_desde_y_excluye_hasta(fabrica, ahora):
    repo = fabrica.lecturas(SIM_01)
    en_desde = repo.guardar(SIM_01, lectura_entrante(SIM_01, ahora))
    repo.guardar(SIM_01, lectura_entrante(SIM_01, ahora + HORA))
    assert repo.listar(1, 7, ahora, ahora + HORA, 10) == [en_desde]


def test_listar_ordena_de_la_mas_reciente_a_la_mas_antigua(fabrica, ahora):
    repo = fabrica.lecturas(SIM_01)
    viejas = [repo.guardar(SIM_01, lectura_entrante(SIM_01, ahora + timedelta(minutes=m))) for m in (5, 1, 3)]
    por_antiguedad = sorted(viejas, key=lambda x: x.marca_de_tiempo, reverse=True)
    assert repo.listar(1, 7, ahora - HORA, ahora + HORA, 10) == por_antiguedad


def test_el_limite_recorta_conservando_las_mas_recientes(fabrica, ahora):
    repo = fabrica.lecturas(SIM_01)
    lecturas = [repo.guardar(SIM_01, lectura_entrante(SIM_01, ahora + timedelta(minutes=m))) for m in (1, 2, 3)]
    assert repo.listar(1, 7, ahora - HORA, ahora + HORA, 2) == [lecturas[2], lecturas[1]]
