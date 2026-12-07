"""Procesa la cola de ingestas (ADR 0050). Nunca aprueba: solo deja el Manual pendiente."""
import re

from django.utils import timezone

from aplicaciones.bitacora.models import Entrada
from aplicaciones.componentes.models import FichaDeModelo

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
    ingesta.tareas = datos.get("tareas_extraidas") or []
    ingesta.error_codigo = ""
    ingesta.error_detalle = ""
    ingesta.save()
    Entrada.objects.create(
        pyme=ingesta.pyme, actor_tipo=Entrada.ActorTipo.PERSONA, usuario=ingesta.solicitado_por,
        accion="ingestar manual", referencia=f"ingesta:{ingesta.pk} manual:{documento_id}",
    )
    return ingesta


def aplicar_tareas_confirmadas(ingesta: IngestaDeManual) -> int:
    """S3: solo las tareas que R-01 confirmó pasan a la Ficha de modelo aprobada."""
    confirmadas = [t for t in ingesta.tareas if t.get("confirmada")]
    if not confirmadas:
        return 0
    mantenimiento = []
    for tarea in confirmadas:
        cantidad = re.search(r"\d+(?:[.,]\d+)?", str(tarea.get("cada_cuanto") or ""))
        numero = int(float(cantidad.group().replace(",", "."))) if cantidad else None
        unidad = tarea.get("unidad") or ""
        mantenimiento.append({
            "tarea": tarea.get("tarea", "")[:120],
            "como": tarea.get("como", "")[:200],
            "cada_cuanto": tarea.get("cada_cuanto", "")[:40],
            "meses": numero if unidad == "meses" else None,
            "horas": numero if unidad == "horas" else None,
            "pagina": tarea.get("pagina"),
            "documento_id": ingesta.documento_id,
            "hash_contenido": ingesta.hash_contenido,
            "confianza": tarea.get("confianza"),
            "fuente": f"{ingesta.fuente} · M-{ingesta.documento_id}#p{tarea.get('pagina', 1)}",
        })
    FichaDeModelo.objects.de(ingesta.pyme).update_or_create(
        marca=ingesta.marca, modelo=ingesta.modelo,
        defaults={
            "pyme": ingesta.pyme,
            "nombre": f"{ingesta.marca} {ingesta.modelo}".strip(),
            "uso_previsto": "", "mantenimiento": mantenimiento,
            "fuente": ingesta.fuente[:200], "url_oficial": ingesta.url,
            "fecha_verificacion": timezone.localdate(), "aprobado": True,
            "aprobado_por": ingesta.solicitado_por, "aprobado_en": timezone.now(),
            "activo": True,
        },
    )
    return len(mantenimiento)


PALABRAS = re.compile(r"[a-záéíóúñ]{3,}")
VACIAS = {"cada", "cuanto", "que", "los", "las", "del", "por", "para", "con", "como", "esta", "este", "se", "su", "una", "un", "porque"}


def consultar_borrador(ingesta: IngestaDeManual, pregunta: str) -> dict:
    """Consulta determinista sobre el borrador: citas `I-`, nunca `M-` ni una acción."""
    secciones, numero, texto = [], 0, []
    for linea in ingesta.markdown.splitlines():
        marca = re.search(r"<!--\s*pagina:\s*\d+\s*-->", linea, re.IGNORECASE)
        if marca:
            if texto:
                secciones.append({"ordinal": numero, "texto": " ".join(texto)})
            numero += 1
            texto = []
            continue
        if linea.strip() and not linea.lstrip().startswith("#"):
            texto.append(linea.strip())
    if texto:
        secciones.append({"ordinal": max(numero, 1), "texto": " ".join(texto)})

    terminos = [p for p in PALABRAS.findall(pregunta.lower()) if p not in VACIAS]
    mejor, puntos = None, 0
    for seccion in secciones:
        cuerpo = PALABRAS.findall(seccion["texto"].lower())
        cuenta = sum(1 for termino in terminos if any(termino[:4] in palabra[:6] for palabra in cuerpo))
        if cuenta > puntos:
            mejor, puntos = seccion, cuenta
    if mejor is None or puntos == 0:
        return {"respuesta": "No encontré esa información en el borrador.", "citas": [], "estado": "sin_evidencia"}

    inicio = 0
    for termino in terminos:
        pos = mejor["texto"].lower().find(termino[:4])
        if pos >= 0:
            inicio = max(0, pos - 40)
            break
    return {
        "respuesta": f"Contenido no aprobado: {mejor['texto'][inicio:inicio + 240]}",
        "citas": [f"I-{ingesta.pk}#s{mejor['ordinal']}"],
        "estado": "contenido_no_aprobado",
    }
