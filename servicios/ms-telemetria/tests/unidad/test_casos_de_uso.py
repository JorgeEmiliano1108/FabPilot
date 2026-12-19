"""Casos de uso con los adaptadores de memoria, que cumplen las mismas suites de contrato que los de PostgreSQL (DT-28): sin base de
datos, sin FastAPI (P-I01 en su parte de dominio). Solo el agregado de calidad sigue siendo un doble: la memoria no puede producirlo."""
from datetime import datetime, timedelta, timezone

import pytest

from ms_telemetria.adaptadores.salida.memoria import RepositorioDispositivosMemoria, RepositorioLecturasMemoria, RegistroDeRechazosMemoria
from ms_telemetria.dominio.casos_de_uso import (ConsultarLecturas, RecibirLectura, RegistrarDispositivo,
                                                  RegistrarRechazoDeEsquema, ResumirCalidad, hash_de_token)
from ms_telemetria.dominio.errores import ConsultaNoPermitida, DispositivoDesconocido, TokenDeOtroDispositivo
from ms_telemetria.dominio.modelos import CalidadDeMaquina, Dispositivo, LecturaEntrante, MotivoDeRechazo

AHORA = datetime.now(timezone.utc)


class Rechazos(RegistroDeRechazosMemoria):
    """La memoria no atribuye calidad a ninguna máquina (no guarda Lecturas por dispositivo); este doble la fija para ND-03."""

    def __init__(self):
        super().__init__()
        self.calidad_guardada = []

    def calidad(self, pyme_id, desde, hasta):
        return self.calidad_guardada if pyme_id == 1 else []

    @property
    def registro(self):
        """Vista (dispositivo, motivo) de lo registrado; la memoria agrega por clave y motivo."""
        return [(None if c == "desconocido" else c, m) for c, m, _ in self.registros]


def dispositivos_conocidos():
    d = RepositorioDispositivosMemoria()
    d.sembrar(hash_de_token("token-sim-01"), Dispositivo(id="sim-01", pyme_id=1, maquina_id=7))
    d.sembrar(hash_de_token("token-sim-02"), Dispositivo(id="sim-02", pyme_id=2, maquina_id=9))
    return d


@pytest.fixture
def mundo():
    d, l, r = dispositivos_conocidos(), RepositorioLecturasMemoria(), Rechazos()
    return d, l, r, RecibirLectura(d, l, r)


def entrante(dispositivo="sim-01"):
    return LecturaEntrante(dispositivo_id=dispositivo, marca_de_tiempo=AHORA, valores={"vibracion_mm_s": 7.8})


def test_guarda_con_pyme_y_maquina_del_dispositivo(mundo):
    _, lecturas, _, recibir = mundo
    guardada = recibir("token-sim-01", entrante())
    assert (guardada.pyme_id, guardada.maquina_id, guardada.etiqueta) == (1, 7, "L-1")
    assert len(lecturas.todas()) == 1


def test_token_desconocido_se_rechaza_y_se_registra(mundo):
    _, lecturas, rechazos, recibir = mundo
    with pytest.raises(DispositivoDesconocido):
        recibir("inventado", entrante())
    assert lecturas.todas() == [] and rechazos.registro[0][0] is None


def test_token_de_otro_dispositivo_es_403_y_no_guarda(mundo):
    _, lecturas, rechazos, recibir = mundo
    with pytest.raises(TokenDeOtroDispositivo):
        recibir("token-sim-02", entrante("sim-01"))  # P-S04
    assert lecturas.todas() == [] and rechazos.registro == [("sim-02", "token de otro dispositivo")]


def test_el_token_solo_se_conoce_como_hash():
    assert hash_de_token("abc") != "abc" and len(hash_de_token("abc")) == 64


def test_registra_rechazo_de_esquema_sin_contenido(mundo):
    d, _, r, _ = mundo
    RegistrarRechazoDeEsquema(d, r)("token-sim-01", ["valores", "marca_de_tiempo"])
    assert r.registro == [("sim-01", "fuera de esquema: valores, marca_de_tiempo")]


def test_consulta_limita_ventana_y_filas():
    consultar = ConsultarLecturas(RepositorioLecturasMemoria())
    with pytest.raises(ConsultaNoPermitida):
        consultar(1, 7, AHORA - timedelta(days=31), AHORA, 10)
    with pytest.raises(ConsultaNoPermitida):
        consultar(1, 7, AHORA, AHORA - timedelta(days=1), 10)
    with pytest.raises(ConsultaNoPermitida):
        consultar(1, 7, AHORA - timedelta(days=1), AHORA, 5001)
    assert consultar(1, 7, AHORA - timedelta(days=30), AHORA, 10) == []


def test_ultimas_devuelve_solo_la_mas_reciente_por_maquina_y_pyme():
    """C-03 pide una sola vez las últimas Lecturas de la PYME: sin esto el panel hace N llamadas."""
    lecturas = RepositorioLecturasMemoria()
    for id_, pyme, maquina, desfase, valores in ((1, 1, 7, timedelta(hours=2), {"vibracion_mm_s": 1.0}), (2, 1, 7, timedelta(0), {"vibracion_mm_s": 2.0}),
                                                  (3, 1, 8, timedelta(minutes=5), {"temperatura_c": 40.0}), (4, 2, 9, timedelta(0), {"temperatura_c": 50.0})):
        lecturas.guardar(Dispositivo(id=f"sim-0{id_}", pyme_id=pyme, maquina_id=maquina),
                         LecturaEntrante(dispositivo_id=f"sim-0{id_}", marca_de_tiempo=AHORA - desfase, valores=valores))
    assert ConsultarLecturas(lecturas).ultimas(1) == [
        (7, AHORA), (8, AHORA - timedelta(minutes=5)),
    ]
    assert ConsultarLecturas(lecturas).ultimas(3) == []


def test_registrar_dispositivo_guarda_solo_el_hash_y_devuelve_el_token_una_vez():
    """DT-80: la CLI deja de insertar a mano y pasa por el mismo puerto que sirve la ingesta."""
    dispositivos = RepositorioDispositivosMemoria()
    token = RegistrarDispositivo(dispositivos)("sim-03", 1, 7)
    assert token and len(token) >= 32
    assert dispositivos.buscar_por_hash_de_token(hash_de_token(token)) == Dispositivo(id="sim-03", pyme_id=1, maquina_id=7)
    assert list(dispositivos._por_hash) == [hash_de_token(token)] and token not in dispositivos._por_hash  # solo el hash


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
