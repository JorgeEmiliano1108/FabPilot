"""DT-08: contexto TLS para las llamadas HTTP internas del núcleo.

En producción la CA se monta como secreto; en pruebas no existe el archivo y se devuelve `None`,
así que las suites siguen funcionando sin red ni certificados.
"""
import os
import ssl


def contexto_tls_interno() -> ssl.SSLContext | None:
    ruta = os.environ.get("CA_CERT_FILE", "/run/secrets/ca.crt")
    return ssl.create_default_context(cafile=ruta) if os.path.exists(ruta) else None
