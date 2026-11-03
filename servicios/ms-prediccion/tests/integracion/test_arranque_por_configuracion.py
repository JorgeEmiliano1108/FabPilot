"""TL-3: el arranque elige los adaptadores por clave de configuración; el dominio no ramifica por proveedor."""
from datetime import datetime, timedelta, timezone

import pytest

from ms_prediccion.adaptadores.salida import memoria
from ms_prediccion.adaptadores.salida.clientes_http import ClienteAlertasNucleo, ClienteTelemetria
from ms_prediccion.adaptadores.salida.modelo_y_almacen import AlmacenEnMemoria
from ms_prediccion.arranque.principal import crear_adaptadores
from ms_prediccion.dominio.casos_de_uso import EvaluarMaquina
from ms_prediccion.dominio.modelos import LecturaResumen, MaquinaAEvaluar

AHORA = datetime(2026, 10, 25, 14, 0, tzinfo=timezone.utc)


class ModeloFijo:
    def puntuar(self, lecturas):
        return 0.9


def test_la_clave_memoria_entrega_los_adaptadores_de_memoria():
    lecturas, _, alertas, almacen = crear_adaptadores("memoria")
    assert isinstance(lecturas, memoria.ProveedorDeLecturasMemoria)
    assert isinstance(alertas, memoria.PublicadorDeAlertasMemoria)
    assert isinstance(almacen, AlmacenEnMemoria)


def test_la_clave_http_entrega_los_clientes_sin_conectar(monkeypatch):
    monkeypatch.setenv("CLAVE_SA_03", "k3" * 20)
    lecturas, _, alertas, _ = crear_adaptadores("http")
    assert isinstance(lecturas, ClienteTelemetria) and isinstance(alertas, ClienteAlertasNucleo)


def test_una_clave_desconocida_falla_nombrando_las_validas():
    with pytest.raises(RuntimeError, match="http.*memoria|memoria.*http"):
        crear_adaptadores("kafka")


def test_el_mismo_caso_de_uso_evalua_con_los_adaptadores_de_memoria():
    lecturas, _, alertas, almacen = crear_adaptadores("memoria")
    lecturas.sembrar(1, 7, LecturaResumen(id="L-1", marca_de_tiempo=AHORA - timedelta(hours=1), valores={"vibracion_mm_s": 7.8}))

    puntaje = EvaluarMaquina(lecturas, ModeloFijo(), alertas, almacen, ahora=lambda: AHORA)(MaquinaAEvaluar(pyme_id=1, maquina_id=7, umbral=0.7))

    assert puntaje.supera_el_umbral and alertas.creadas == [puntaje] and almacen.obtener(1, 7) == puntaje
