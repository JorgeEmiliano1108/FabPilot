"""Contrato de RepositorioDispositivos (TL-2): lo cumplen el adaptador de memoria y el de PostgreSQL."""
from ms_telemetria.dominio.casos_de_uso import hash_de_token
from ms_telemetria.dominio.modelos import Dispositivo

SIM_01 = Dispositivo(id="sim-01", pyme_id=1, maquina_id=7)
SIM_02 = Dispositivo(id="sim-02", pyme_id=2, maquina_id=9)


def test_encuentra_el_dispositivo_registrado_por_el_hash_de_su_token(fabrica):
    repo = fabrica.dispositivos(("tok-1", SIM_01, True))
    assert repo.buscar_por_hash_de_token(hash_de_token("tok-1")) == SIM_01


def test_un_hash_desconocido_no_devuelve_nada(fabrica):
    repo = fabrica.dispositivos(("tok-1", SIM_01, True))
    assert repo.buscar_por_hash_de_token(hash_de_token("otro")) is None


def test_cada_hash_devuelve_su_propio_dispositivo(fabrica):
    repo = fabrica.dispositivos(("tok-1", SIM_01, True), ("tok-2", SIM_02, True))
    assert repo.buscar_por_hash_de_token(hash_de_token("tok-2")) == SIM_02
    assert repo.buscar_por_hash_de_token(hash_de_token("tok-1")) == SIM_01


def test_un_dispositivo_dado_de_baja_no_se_encuentra(fabrica):
    repo = fabrica.dispositivos(("tok-1", SIM_01, False))
    assert repo.buscar_por_hash_de_token(hash_de_token("tok-1")) is None


def test_retirar_una_pyme_apaga_solo_sus_dispositivos_y_dice_cuales(fabrica):
    """DT-42: durante un incidente se cortan los dispositivos de una PYME, sin tocar a las demás."""
    propio, ajeno = Dispositivo(id="d-1", pyme_id=1, maquina_id=7), Dispositivo(id="d-2", pyme_id=2, maquina_id=9)
    retirado = Dispositivo(id="d-3", pyme_id=1, maquina_id=8)
    repo = fabrica.dispositivos(("t1", propio, True), ("t2", ajeno, True), ("t3", retirado, False))

    assert repo.retirar_de_pyme(1) == ["d-1"]  # el ya retirado no se cuenta: así no se reactiva por error
    assert repo.buscar_por_hash_de_token(hash_de_token("t1")) is None
    assert repo.buscar_por_hash_de_token(hash_de_token("t2")) == ajeno


def test_reactivar_exige_que_el_dispositivo_sea_de_esa_pyme(fabrica):
    propio, ajeno = Dispositivo(id="d-1", pyme_id=1, maquina_id=7), Dispositivo(id="d-2", pyme_id=2, maquina_id=9)
    repo = fabrica.dispositivos(("t1", propio, False), ("t2", ajeno, False))

    assert repo.reactivar(1, ["d-1", "d-2"]) == ["d-1"]
    assert repo.buscar_por_hash_de_token(hash_de_token("t1")) == propio
    assert repo.buscar_por_hash_de_token(hash_de_token("t2")) is None
