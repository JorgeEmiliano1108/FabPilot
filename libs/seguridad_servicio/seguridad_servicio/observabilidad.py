"""Solo para las pruebas de esta librería.

En los servicios, `generar-seguridad.py` escribe la copia real de `libs/observabilidad/` en el mismo paquete. Aquí se reexporta el
paquete de la librería hermana para que `verificador.py` se pruebe sin duplicar el envelope.
"""
from observabilidad.registro import FormatoJson, evento, marcar, sanear_identificador

__all__ = ["FormatoJson", "evento", "marcar", "sanear_identificador"]
