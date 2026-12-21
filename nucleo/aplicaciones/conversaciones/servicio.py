"""Caso de uso de la Conversación en C-03 (ADR 0052/0054). Solo lee contexto y guarda mensajes."""
import hashlib
import json
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from typing import Any

from django.apps import apps
from django.conf import settings
from django.db import close_old_connections, transaction
from django.utils import timezone

from aplicaciones.alertas.models import Alerta, Diagnostico, Evidencia
from aplicaciones.bitacora.models import Entrada
from aplicaciones.pymes.models import Pyme

from . import cliente
from .models import Conversacion, MensajeDeConversacion

_LANZADOR = ThreadPoolExecutor(max_workers=2, thread_name_prefix="conversacion")
# Un mensaje En proceso más viejo que esto se dio por abandonado (el proceso murió) y se recupera.
MARGEN_EN_PROCESO = timedelta(minutes=10)


def _en_hilo(func: Callable[[], object]) -> Callable[[], object]:
    """Envuelve el trabajo del hilo: conexión propia y siempre cerrada al terminar (DT-101)."""
    def tarea() -> None:
        close_old_connections()
        try:
            func()
        finally:
            close_old_connections()
    return tarea


def lanzar(func: Callable[[], object]) -> None:
    _LANZADOR.submit(_en_hilo(func))


def _responder_por_http(contexto: dict[str, Any], traza_id: str) -> dict[str, Any]:
    return cliente.responder(contexto, traza_id)


def contexto_estable(pyme: Pyme, maquina_id: int) -> dict[str, Any] | None:
    """ADR 0054: CAG selectivo de la Ficha aprobada, con hash para invalidar."""
    if not settings.CAG_HABILITADA:
        return None
    maquina = apps.get_model("activos", "Maquina").objects.de(pyme).filter(pk=maquina_id).first()
    if maquina is None or not maquina.marca or not maquina.modelo:
        return None
    Ficha = apps.get_model("componentes", "FichaDeModelo")
    ficha = (Ficha.objects.de(maquina.pyme)
             .filter(marca=maquina.marca, modelo=maquina.modelo, aprobado=True, activo=True).first())
    if ficha is None:
        return None
    cuerpo = json.dumps(ficha.mantenimiento or [], ensure_ascii=False, sort_keys=True)
    return {
        "referencia": f"F-{ficha.pk}", "hash": hashlib.sha256(cuerpo.encode()).hexdigest()[:16],
        "tipo": "ficha", "texto": ficha.markdown[:2000], "fuente": ficha.fuente,
    }


def contexto_existe(pyme: Pyme, tipo: str, contexto_id: int) -> bool:
    """El contexto es un recurso de la PYME del token: si no es suyo, no existe (RF-02)."""
    if tipo == "alerta":
        return Alerta.objects.de(pyme).filter(pk=contexto_id).exists()
    from aplicaciones.activos.models import Maquina
    return Maquina.objects.de(pyme).filter(pk=contexto_id).exists()


def _diagnostico_para_contexto(conversacion: Conversacion, alerta_id: int | None) -> dict[str, Any] | None:
    """Foto de solo lectura del Diagnóstico que la persona está cuestionando (ADR 0052)."""
    if alerta_id is None:
        return None
    diagnostico = Diagnostico.objects.de(conversacion.pyme).filter(alerta_id=alerta_id).first()
    if diagnostico is None:
        return None
    return {
        "id": diagnostico.pk,
        "estado": diagnostico.estado,
        "causa": diagnostico.causa_probable[:300],
        "traza_id": diagnostico.traza_id[:64],
        "evidencia": [
            {"referencia": e.referencia[:64], "tipo": e.tipo, "resumen": e.resumen[:300],
             "fuente": e.fuente[:120], "pagina": e.pagina}
            for e in Evidencia.objects.de(conversacion.pyme).filter(diagnostico=diagnostico)[:20]
        ],
    }


def contexto_para(conversacion: Conversacion) -> dict[str, Any]:
    if conversacion.contexto_tipo == "alerta":
        alerta = Alerta.objects.de(conversacion.pyme).get(pk=conversacion.contexto_id)
        maquina = alerta.maquina
        alerta_id = alerta.pk
    elif conversacion.contexto_tipo == "mantenimiento":
        from aplicaciones.activos.models import Maquina
        maquina = Maquina.objects.de(conversacion.pyme).get(pk=conversacion.contexto_id)
        alerta_id = None
    else:
        raise ValueError("Contexto de conversación no soportado.")
    return {
        "pyme_id": conversacion.pyme_id, "maquina_id": maquina.pk, "alerta_id": alerta_id,
        "mantenimiento_id": conversacion.contexto_id if alerta_id is None else None,
        "marca": maquina.marca, "modelo": maquina.modelo,
        "diagnostico": _diagnostico_para_contexto(conversacion, alerta_id),
    }


def enviar_mensaje(conversacion: Conversacion, pregunta: str) -> MensajeDeConversacion:
    # Estado recuperable (DT-101): un En proceso huérfano no puede quedarse así para siempre.
    MensajeDeConversacion.objects.de(conversacion.pyme).filter(
        conversacion=conversacion, rol="asistente", estado="en_proceso",
        creado_en__lt=timezone.now() - MARGEN_EN_PROCESO,
    ).update(estado="incompleto")
    MensajeDeConversacion.objects.create(
        pyme=conversacion.pyme, conversacion=conversacion, rol="persona",
        contenido=pregunta[:500], estado="completo",
    )
    return MensajeDeConversacion.objects.create(
        pyme=conversacion.pyme, conversacion=conversacion, rol="asistente", estado="en_proceso",
    )


def procesar_mensaje(mensaje: MensajeDeConversacion, pregunta: str,
                     responder: Callable[[dict[str, Any], str], dict[str, Any]] | None = None) -> MensajeDeConversacion:
    conversacion = mensaje.conversacion
    # Historial de ambos roles: la pregunta de la persona también es contexto del Asistente.
    historial = [
        {"rol": m.rol, "contenido": m.contenido}
        for m in MensajeDeConversacion.objects.de(conversacion.pyme)
        .filter(conversacion=conversacion, pk__lt=mensaje.pk, estado="completo")
        .order_by("-creado_en")[:6]
    ]
    try:
        contexto = contexto_para(conversacion)
        contexto["historial"] = list(reversed(historial))
        contexto["contexto_estable"] = contexto_estable(conversacion.pyme, contexto["maquina_id"])
        contexto["pregunta"] = pregunta[:500]
        datos = (responder or _responder_por_http)(contexto, f"conv-{mensaje.pk}")
    except Exception:
        mensaje.estado = "incompleto"
        mensaje.contenido = "El Asistente no está disponible ahora."
        conversacion.estado = Conversacion.Estado.INCOMPLETO
    else:
        mensaje.estado = datos.get("estado", "incompleto")
        mensaje.contenido = datos.get("respuesta", "")
        mensaje.citas = datos.get("citas") or []
        mensaje.traza_id = datos.get("traza_id") or ""
        conversacion.estado = (Conversacion.Estado.COMPLETO if mensaje.estado == "completo"
                               else Conversacion.Estado.INCOMPLETO)
        conversacion.traza_id = mensaje.traza_id
    # Todo o nada: si la bitácora falla, el mensaje queda En proceso y la recuperación lo retoma (DT-101).
    with transaction.atomic():
        mensaje.save(update_fields=["estado", "contenido", "citas", "traza_id"])
        conversacion.save(update_fields=["estado", "traza_id", "actualizado_en"])
        Entrada.objects.create(
            pyme=conversacion.pyme, actor_tipo=Entrada.ActorTipo.PERSONA, usuario=conversacion.usuario,
            tipo=Entrada.Tipo.AGENTE,
            accion="consultar asistente", referencia=f"conversacion:{conversacion.pk}",
        )
    return mensaje
