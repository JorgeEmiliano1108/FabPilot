"""Los logs de seguridad salen hacia C-03 sin bloquear ni tumbar ms-agentes."""
import logging

from ms_agentes.adaptadores.salida.registro_remoto import ManejadorRemotoDeLogs


def _logger(nombre):
    logger = logging.getLogger(nombre)
    logger.handlers.clear()
    logger.setLevel(logging.INFO)
    logger.propagate = False
    return logger


def test_agrupa_y_envia_lo_que_quede_al_cerrar():
    enviados = []
    manejador = ManejadorRemotoDeLogs(componente="ms-agentes", enviar=enviados.extend, lote=2, intervalo=0.01)
    logger = _logger("seguridad-de-prueba")
    logger.addHandler(manejador)
    try:
        logger.info("uno", extra={"campos": {"evento": "e1", "solicitud": "s1"}})
        logger.warning("dos")
        logger.error("tres")
    finally:
        logger.removeHandler(manejador)
        manejador.close()

    assert [e["mensaje"] for e in enviados] == ["uno", "dos", "tres"]
    assert enviados[0]["evento"] == "e1"
    assert enviados[0]["solicitud"] == "s1"
    assert enviados[1]["nivel"] == "aviso"


def test_enmascara_antes_de_enviar():
    enviados = []
    manejador = ManejadorRemotoDeLogs(
        componente="ms-agentes", enviar=enviados.extend,
        enmascarar=lambda texto: texto.replace("juan@ejemplo.mx", "[correo]"),
        lote=1, intervalo=0.01)
    logger = _logger("seguridad-de-prueba-mascara")
    logger.addHandler(manejador)
    try:
        logger.warning("fallo de juan@ejemplo.mx")
    finally:
        logger.removeHandler(manejador)
        manejador.close()

    assert "juan@ejemplo.mx" not in enviados[0]["mensaje"]


def test_un_fallo_de_envio_no_sube_al_llamador():
    def falla(_lote):
        raise RuntimeError("sin red")

    manejador = ManejadorRemotoDeLogs(componente="ms-agentes", enviar=falla, lote=1, intervalo=0.01)
    logger = _logger("seguridad-de-prueba-fallo")
    logger.addHandler(manejador)
    try:
        logger.error("fallo")
    finally:
        logger.removeHandler(manejador)
        manejador.close()  # no lanza
