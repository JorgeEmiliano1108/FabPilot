"""Procesa la cola de ingestas (ADR 0050). Nunca aprueba: solo deja el Manual pendiente."""
from aplicaciones.bitacora.models import Entrada

from . import cliente_ingesta, repositorio
from .fuentes import hosts_permitidos, url_aceptable
from .models import IngestaDeManual


class ErrorDeExtraccion(Exception):
    def __init__(self, codigo: str, mensaje: str):
        super().__init__(mensaje)
        self.codigo = codigo


def _fallar(ingesta: IngestaDeManual, codigo: str, detalle: str) -> IngestaDeManual:
    ingesta.estado = IngestaDeManual.Estado.FALLIDA
    ingesta.error_codigo = codigo[:48]
    ingesta.error_detalle = detalle[:200]
    ingesta.save(update_fields=["estado", "error_codigo", "error_detalle", "actualizado_en"])
    return ingesta


def procesar_ingesta(ingesta: IngestaDeManual, *, extraer=None, repositorio_mod=repositorio) -> IngestaDeManual:
    """`extraer` se inyecta en pruebas; en producción habla con C-11 con SA-06."""
    if ingesta.documento_id and ingesta.estado in (IngestaDeManual.Estado.PENDIENTE, IngestaDeManual.Estado.APROBADA):
        return ingesta

    correcto, motivo = url_aceptable(ingesta.url, hosts_permitidos())
    if not correcto:
        return _fallar(ingesta, motivo, "La fuente no pasó la validación de allowlist.")

    ingesta.estado = IngestaDeManual.Estado.EXTRAYENDO
    ingesta.save(update_fields=["estado", "actualizado_en"])
    try:
        datos = (extraer(ingesta.url) if extraer is not None
                 else cliente_ingesta.extraer(ingesta.url, ingesta.marca, ingesta.modelo))
        if not isinstance(datos, dict) or not all(datos.get(k) for k in ("markdown", "fuente", "url", "hash_contenido")):
            raise ErrorDeExtraccion("respuesta_invalida", "C-11 devolvió una respuesta incompleta.")
        markdown = datos["markdown"]
        if not markdown.strip():
            raise ErrorDeExtraccion("sin_texto", "La fuente no tiene texto utilizable.")

        documento_id = repositorio_mod.crear_documento(
            pyme_id=ingesta.pyme_id, marca=ingesta.marca, modelo=ingesta.modelo,
            fuente=datos["fuente"], url=datos["url"], hash_contenido=datos["hash_contenido"],
            markdown=markdown,
        )
        repositorio_mod.indexar(
            pyme_id=ingesta.pyme_id, documento_id=documento_id, marca=ingesta.marca, modelo=ingesta.modelo,
            hash_contenido=datos["hash_contenido"], markdown=markdown,
        )
    except Exception as exc:
        return _fallar(ingesta, getattr(exc, "codigo", "extraccion_fallida"), str(exc))

    ingesta.estado = IngestaDeManual.Estado.PENDIENTE
    ingesta.documento_id = documento_id
    ingesta.fuente = datos["fuente"]
    ingesta.markdown = markdown
    ingesta.hash_contenido = datos["hash_contenido"]
    ingesta.paginas = int(datos.get("paginas") or 0)
    ingesta.metadatos = datos.get("metadatos") or {}
    ingesta.error_codigo = ""
    ingesta.error_detalle = ""
    ingesta.save()
    Entrada.objects.create(
        pyme=ingesta.pyme, actor_tipo=Entrada.ActorTipo.PERSONA, usuario=ingesta.solicitado_por,
        accion="ingestar manual", referencia=f"ingesta:{ingesta.pk} manual:{documento_id}",
    )
    return ingesta
