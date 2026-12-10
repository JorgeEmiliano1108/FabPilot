"""RNF-06 / ADR 0042: los eventos de seguridad estructurados se persisten enmascarados para R-05."""
import logging

from aplicaciones.observacion.models import RegistroDeSistema
from aplicaciones.observacion.manejador import ManejadorDeLogs


def test_el_manejador_persiste_el_evento_estructurado_enmascarado(db):
    logger = logging.getLogger("seguridad")
    manejador = ManejadorDeLogs()
    logger.addHandler(manejador)
    try:
        logger.info("acceso_correcto", extra={"campos": {
            "evento": "acceso_correcto", "solicitud": "req-1",
            "mensaje": "Entró juan@ejemplo.mx", "usuario": 5,
        }})
    finally:
        logger.removeHandler(manejador)

    registro = RegistroDeSistema.objects.get()
    assert registro.nivel == "info"
    assert registro.componente == "seguridad"
    assert registro.evento == "acceso_correcto"
    assert registro.solicitud == "req-1"
    assert "juan@ejemplo.mx" not in registro.mensaje


def test_un_fallo_al_persistir_nunca_sube_al_llamador(db, monkeypatch):
    manejador = ManejadorDeLogs()

    def falla(*args, **kwargs):
        raise RuntimeError("base de datos caída")

    monkeypatch.setattr(RegistroDeSistema.objects, "create", falla)
    registro = logging.LogRecord("seguridad", logging.ERROR, __file__, 1, "fallo", (), None)

    manejador.emit(registro)  # no lanza


def test_los_logs_de_la_propia_base_no_se_persisten_para_no_recursar(db):
    manejador = ManejadorDeLogs()
    registro = logging.LogRecord("django.db.backends", logging.ERROR, __file__, 1, "fallo", (), None)

    manejador.emit(registro)

    assert not RegistroDeSistema.objects.exists()
