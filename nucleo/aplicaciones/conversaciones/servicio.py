"""Caso de uso de la Conversación en C-03 (ADR 0052/0054). Solo lee contexto y guarda mensajes."""
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor

from django.apps import apps
from django.conf import settings

from aplicaciones.alertas.models import Alerta
from aplicaciones.bitacora.models import Entrada

from . import cliente
from .models import Conversacion, MensajeDeConversacion

_LANZADOR = ThreadPoolExecutor(max_workers=2, thread_name_prefix="conversacion")


def lanzar(func) -> None:
    _LANZADOR.submit(func)


def _responder_por_http(contexto: dict, traza_id: str) -> dict:
    return cliente.responder(contexto, traza_id)


def contexto_estable(pyme, maquina_id: int) -> dict | None:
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


def contexto_para(conversacion: Conversacion) -> dict:
    pyme_id = conversacion.pyme_id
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
        "pyme_id": pyme_id, "maquina_id": maquina.pk, "alerta_id": alerta_id,
        "mantenimiento_id": conversacion.contexto_id if alerta_id is None else None,
        "marca": maquina.marca, "modelo": maquina.modelo,
    }


def enviar_mensaje(conversacion: Conversacion, pregunta: str) -> MensajeDeConversacion:
    MensajeDeConversacion.objects.create(
        pyme=conversacion.pyme, conversacion=conversacion, rol="persona",
        contenido=pregunta[:500], estado="completo",
    )
    return MensajeDeConversacion.objects.create(
        pyme=conversacion.pyme, conversacion=conversacion, rol="asistente", estado="en_proceso",
    )


def procesar_mensaje(mensaje: MensajeDeConversacion, responder=None) -> MensajeDeConversacion:
    conversacion = mensaje.conversacion
    historial = [
        {"rol": m.rol, "contenido": m.contenido}
        for m in MensajeDeConversacion.objects.de(conversacion.pyme)
        .filter(conversacion=conversacion, rol="asistente", estado="completo")
        .order_by("-creado_en")[:6]
    ]
    contexto = contexto_para(conversacion)
    contexto["historial"] = list(reversed(historial))
    contexto["contexto_estable"] = contexto_estable(conversacion.pyme, contexto["maquina_id"])
    contexto["pregunta"] = mensaje.contenido
    try:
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
    mensaje.save(update_fields=["estado", "contenido", "citas", "traza_id"])
    conversacion.save(update_fields=["estado", "traza_id", "actualizado_en"])
    Entrada.objects.create(
        pyme=conversacion.pyme, actor_tipo=Entrada.ActorTipo.PERSONA, usuario=conversacion.usuario,
        accion="consultar asistente", referencia=f"conversacion:{conversacion.pk}",
    )
    return mensaje
