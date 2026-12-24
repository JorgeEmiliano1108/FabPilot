"""Persiste una copia acotada de los logs estructurados en RegistroDeSistema (R-05).

Reglas:
- nunca lanza hacia el llamador: un fallo de base de datos no puede tumbar la petición;
- nunca escribe los logs de la propia capa de datos ni los suyos: eso recursaría;
- enmascara antes de guardar y no guarda el detalle de la excepción.
"""
import logging
import threading

from nucleo_comun.enmascarado import enmascarar

_local = threading.local()

# La escritura en la base y el propio registro de logs no se persisten.
IGNORADOS = ("django.db", "django.db.backends", "observacion", __name__)


class ManejadorDeLogs(logging.Handler):
    """Handler de solo inserción para la tabla de logs del panel del Administrador."""

    def emit(self, record: logging.LogRecord) -> None:
        if getattr(_local, "escribiendo", False) or record.name.startswith(IGNORADOS):
            return
        _local.escribiendo = True
        try:
            from aplicaciones.observacion.models import RegistroDeSistema

            campos = getattr(record, "campos", None) or {}
            nivel = {"WARNING": "aviso", "ERROR": "error", "CRITICAL": "critico"}.get(record.levelname, "info")
            RegistroDeSistema.objects.create(
                nivel=nivel,
                componente=record.name[:40],
                evento=str(campos.get("evento") or record.name)[:64],
                mensaje=enmascarar(str(campos.get("mensaje") or record.getMessage()), 500),
                solicitud=str(campos.get("solicitud") or "")[:64],
                traza_id=str(campos.get("traza_id") or "")[:64],
            )
        except Exception:
            # Un log que no se puede guardar se descarta en silencio: jamás altera la petición.
            pass
        finally:
            _local.escribiendo = False
