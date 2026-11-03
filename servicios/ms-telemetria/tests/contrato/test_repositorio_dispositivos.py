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
