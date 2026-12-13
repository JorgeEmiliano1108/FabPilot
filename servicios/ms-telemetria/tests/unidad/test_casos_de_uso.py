"""Casos de uso con puertos falsos: sin base de datos, sin FastAPI (P-I01 en su parte de dominio)."""
from datetime import datetime, timedelta, timezone

import pytest

from ms_telemetria.dominio.casos_de_uso import (ConsultarLecturas, RecibirLectura, RegistrarDispositivo,
                                                  RegistrarRechazoDeEsquema, ResumirCalidad, hash_de_token)
from ms_telemetria.dominio.errores import ConsultaNoPermitida, DispositivoDesconocido, TokenDeOtroDispositivo
from ms_telemetria.dominio.modelos import CalidadDeMaquina, Dispositivo, Lectura, LecturaEntrante, MotivoDeRechazo

AHORA = datetime.now(timezone.utc)


class Dispositivos:
    def __init__(self):
        self.por_hash = {hash_de_token("token-sim-01"): Dispositivo(id="sim-01", pyme_id=1, maquina_id=7),
                         hash_de_token("token-sim-02"): Dispositivo(id="sim-02", pyme_id=2, maquina_id=9)}
        self.registrados = []

    def buscar_por_hash_de_token(self, h):
        return self.por_hash.get(h)

    def registrar(self, id, pyme_id, maquina_id, token_hash):
        self.registrados.append((id, pyme_id, maquina_id, token_hash))


class Lecturas:
    def __init__(self):
        self.guardadas = []
        self.ultimas_guardadas = []

    def guardar(self, d, e):
        lectura = Lectura(id=len(self.guardadas) + 1, dispositivo_id=d.id, pyme_id=d.pyme_id, maquina_id=d.maquina_id,
                          marca_de_tiempo=e.marca_de_tiempo, valores=e.valores)
        self.guardadas.append(lectura)
        self.ultimas_guardadas.append(lectura)
        return lectura

    def listar(self, *args):
        return self.guardadas

    def ultimas(self, pyme_id):
        por_maquina = {}
        for x in self.ultimas_guardadas:
            if x.pyme_id == pyme_id and (x.maquina_id not in por_maquina or x.marca_de_tiempo > por_maquina[x.maquina_id]):
                por_maquina[x.maquina_id] = x.marca_de_tiempo
        return sorted(por_maquina.items())


class Rechazos:
    def __init__(self):
        self.registro = []
        self.calidad_guardada = []

    def calidad(self, pyme_id, desde, hasta):
        return self.calidad_guardada if pyme_id == 1 else []

    def registrar(self, dispositivo_id, motivo):
        self.registro.append((dispositivo_id, motivo))


@pytest.fixture
def mundo():
    d, l, r = Dispositivos(), Lecturas(), Rechazos()
    return d, l, r, RecibirLectura(d, l, r)


def entrante(dispositivo="sim-01"):
    return LecturaEntrante(dispositivo_id=dispositivo, marca_de_tiempo=AHORA, valores={"vibracion_mm_s": 7.8})


def test_guarda_con_pyme_y_maquina_del_dispositivo(mundo):
    _, lecturas, _, recibir = mundo
    guardada = recibir("token-sim-01", entrante())
    assert (guardada.pyme_id, guardada.maquina_id, guardada.etiqueta) == (1, 7, "L-1")
    assert len(lecturas.guardadas) == 1


def test_token_desconocido_se_rechaza_y_se_registra(mundo):
    _, lecturas, rechazos, recibir = mundo
    with pytest.raises(DispositivoDesconocido):
        recibir("inventado", entrante())
    assert lecturas.guardadas == [] and rechazos.registro[0][0] is None


def test_token_de_otro_dispositivo_es_403_y_no_guarda(mundo):
    _, lecturas, rechazos, recibir = mundo
    with pytest.raises(TokenDeOtroDispositivo):
        recibir("token-sim-02", entrante("sim-01"))  # P-S04
    assert lecturas.guardadas == [] and rechazos.registro == [("sim-02", "token de otro dispositivo")]


def test_el_token_solo_se_conoce_como_hash():
    assert hash_de_token("abc") != "abc" and len(hash_de_token("abc")) == 64


def test_registra_rechazo_de_esquema_sin_contenido(mundo):
    d, _, r, _ = mundo
    RegistrarRechazoDeEsquema(d, r)("token-sim-01", ["valores", "marca_de_tiempo"])
    assert r.registro == [("sim-01", "fuera de esquema: valores, marca_de_tiempo")]


def test_consulta_limita_ventana_y_filas():
    consultar = ConsultarLecturas(Lecturas())
    with pytest.raises(ConsultaNoPermitida):
        consultar(1, 7, AHORA - timedelta(days=31), AHORA, 10)
    with pytest.raises(ConsultaNoPermitida):
        consultar(1, 7, AHORA, AHORA - timedelta(days=1), 10)
    with pytest.raises(ConsultaNoPermitida):
        consultar(1, 7, AHORA - timedelta(days=1), AHORA, 5001)
    assert consultar(1, 7, AHORA - timedelta(days=30), AHORA, 10) == []


def test_ultimas_devuelve_solo_la_mas_reciente_por_maquina_y_pyme():
    """C-03 pide una sola vez las últimas Lecturas de la PYME: sin esto el panel hace N llamadas."""
    lecturas = Lecturas()
    lecturas.ultimas_guardadas = [
        Lectura(id=1, dispositivo_id="sim-01", pyme_id=1, maquina_id=7,
                marca_de_tiempo=AHORA - timedelta(hours=2), valores={"vibracion_mm_s": 1.0}),
        Lectura(id=2, dispositivo_id="sim-01", pyme_id=1, maquina_id=7,
                marca_de_tiempo=AHORA, valores={"vibracion_mm_s": 2.0}),
        Lectura(id=3, dispositivo_id="sim-02", pyme_id=1, maquina_id=8,
                marca_de_tiempo=AHORA - timedelta(minutes=5), valores={"temperatura_c": 40.0}),
        Lectura(id=4, dispositivo_id="sim-03", pyme_id=2, maquina_id=9,
                marca_de_tiempo=AHORA, valores={"temperatura_c": 50.0}),
    ]
    assert ConsultarLecturas(lecturas).ultimas(1) == [
        (7, AHORA), (8, AHORA - timedelta(minutes=5)),
    ]
    assert ConsultarLecturas(lecturas).ultimas(3) == []


def test_registrar_dispositivo_guarda_solo_el_hash_y_devuelve_el_token_una_vez():
    """DT-80: la CLI deja de insertar a mano y pasa por el mismo puerto que sirve la ingesta."""
    dispositivos = Dispositivos()
    token = RegistrarDispositivo(dispositivos)("sim-03", 1, 7)
    assert token and len(token) >= 32
    (id_, pyme, maquina, guardado), = dispositivos.registrados
    assert (id_, pyme, maquina) == ("sim-03", 1, 7)
    assert guardado == hash_de_token(token) and token not in guardado  # el token no se guarda


def test_el_resumen_de_calidad_limita_la_ventana_igual_que_las_lecturas():
    """ND-03: el agregado de rechazos se consulta por PYME y ventana, con el mismo máximo de 30 días."""
    rechazos = Rechazos()
    rechazos.calidad_guardada = [CalidadDeMaquina(
        maquina_id=7, aceptadas=96, rechazadas=4,
        motivos=[MotivoDeRechazo(motivo="fuera de esquema: valores", conteo=4)])]
    resumir = ResumirCalidad(rechazos)
    assert resumir(1, AHORA - timedelta(days=1), AHORA) == rechazos.calidad_guardada
    assert rechazos.calidad_guardada[0].porcentaje_rechazo == pytest.approx(0.04)
    with pytest.raises(ConsultaNoPermitida):
        resumir(1, AHORA - timedelta(days=31), AHORA)
    with pytest.raises(ConsultaNoPermitida):
        resumir(1, AHORA, AHORA)
