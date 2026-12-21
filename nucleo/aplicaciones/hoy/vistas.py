"""Cola «Hoy» (Dirección A): el servidor centraliza la priorización.

La app no combina listas ni duplica reglas de severidad: pide un solo
recurso y recibe grupos ya ordenados. Cada grupo se calcula por separado y
un fallo en uno no tumba a los demás (carga parcial).
"""
import logging
from collections.abc import Callable
from typing import Any

from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from aplicaciones.alertas.models import Alerta, EstadoDiagnostico
from aplicaciones.cuentas.autenticado import pyme_del_usuario, usuario_de
from aplicaciones.notificaciones.contexto import contexto_de
from aplicaciones.notificaciones.models import Notificacion
from aplicaciones.ordenes.models import Borrador
from aplicaciones.paros.models import Paro
from aplicaciones.pymes.models import Pyme
from nucleo_comun.roles import Rol

registro = logging.getLogger(__name__)

Item = dict[str, Any]


def _maquina_de(registro_: Borrador | Alerta | Paro) -> Item:
    return {"maquina_id": registro_.maquina_id, "maquina_nombre": registro_.maquina.nombre}


def _alerta(a: Alerta) -> Item:
    diag = getattr(a, "diagnostico", None)
    return {
        "tipo": "alerta",
        "id": a.pk,
        "titulo": a.maquina.nombre,
        "detalle": diag.causa_probable if diag else "",
        "estado": diag.estado if diag else EstadoDiagnostico.EN_PROCESO,
        "puntaje": str(a.puntaje),
        "umbral": str(a.umbral),
        "creado": a.creada_en.isoformat(),
        **_maquina_de(a),
    }


def _borrador(b: Borrador) -> Item:
    return {
        "tipo": "borrador",
        "id": b.pk,
        "titulo": b.descripcion,
        "detalle": f"{b.cantidad} · ${b.monto} MXN",
        "estado": b.estado,
        "cantidad": b.cantidad,
        "monto": str(b.monto),
        "creado": b.creado_en.isoformat(),
        **_maquina_de(b),
    }


def _paro(p: Paro) -> Item:
    return {
        "tipo": "paro",
        "id": p.pk,
        "titulo": p.maquina.nombre,
        "detalle": p.causa,
        "estado": "abierto" if p.fin is None else "cerrado",
        "inicio": p.inicio.isoformat(),
        "creado": p.inicio.isoformat(),
        **_maquina_de(p),
    }


def _grupo_decision(pyme: Pyme) -> list[Item]:
    """Lo que espera una decisión humana: borradores pendientes primero (dinero) y
    alertas con diagnóstico completo que aún no originaron un borrador."""
    borradores = Borrador.objects.de(pyme).filter(estado="pendiente").select_related("maquina").order_by("-monto", "creado_en")
    con_borrador = Borrador.objects.de(pyme).exclude(alerta__isnull=True).values_list("alerta_id", flat=True)
    alertas = (
        Alerta.objects.de(pyme)
        .filter(diagnostico__estado=EstadoDiagnostico.COMPLETO)
        .exclude(pk__in=con_borrador)
        .select_related("maquina", "diagnostico")
        .order_by("-puntaje", "-creada_en")
    )
    return [_borrador(b) for b in borradores] + [_alerta(a) for a in alertas]


def _grupo_operacion(pyme: Pyme) -> list[Item]:
    """Paros abiertos, del más viejo al más nuevo: el que lleva más tiempo pesa más."""
    return [_paro(p) for p in Paro.objects.de(pyme).filter(fin__isnull=True).select_related("maquina").order_by("inicio")]


def _mantenimiento(n: Notificacion) -> Item:
    contexto = contexto_de(n.referencia_id)
    return {
        "tipo": "mantenimiento",
        "id": n.pk,
        "titulo": n.titulo,
        "detalle": n.cuerpo,
        "estado": "pendiente",
        "creado": n.creado.isoformat(),
        "maquina_id": contexto.get("maquina_id"),
        "maquina_nombre": "",
    }


def _grupo_mantenimiento(pyme: Pyme) -> list[Item]:
    """Modo Básico (ADR 0062): el aviso de mantenimiento por fecha de compra también es trabajo de Hoy.

    Se leen las Notificaciones de mantenimiento no leídas que crea `generar_notificaciones_mantenimiento`.
    Sin este grupo, una PYME sin sensores vería la cola vacía aunque tenga un mantenimiento vencido.
    """
    consulta = (Notificacion.objects.de(pyme)
                .filter(tipo=Notificacion.Tipo.MANTENIMIENTO, leida=False)
                .order_by("creado"))
    return [_mantenimiento(n) for n in consulta]


def _grupo_analisis(pyme: Pyme) -> list[Item]:
    """El asistente aún trabaja o no tuvo evidencia: se informa, no se pide decisión."""
    estados = [EstadoDiagnostico.EN_PROCESO, EstadoDiagnostico.INCOMPLETO, EstadoDiagnostico.SIN_EVIDENCIA]
    consulta = (
        Alerta.objects.de(pyme)
        .filter(diagnostico__estado__in=estados)
        .select_related("maquina", "diagnostico")
        .order_by("-creada_en")
    )
    return [_alerta(a) for a in consulta]


CALCULADORES: dict[str, Callable[[Pyme], list[Item]]] = {
    "decision": _grupo_decision,
    "operacion": _grupo_operacion,
    "mantenimiento": _grupo_mantenimiento,
    "analisis": _grupo_analisis,
}


class HoyVista(APIView):
    """GET /api/v1/hoy/ — solo R-01. Grupos ordenados y sus conteos."""

    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        if usuario_de(request).rol != Rol.ADMIN:
            raise PermissionDenied("Solo el Administrador ve la cola Hoy.")
        pyme = pyme_del_usuario(request)
        grupos: dict[str, dict[str, Any]] = {}
        for nombre, calcular in CALCULADORES.items():
            try:
                grupos[nombre] = {"items": calcular(pyme), "error": None}
            except Exception:  # un grupo roto no debe tumbar los demás
                registro.exception("Fallo calculando el grupo %s de Hoy", nombre)
                grupos[nombre] = {"items": [], "error": "No pudimos cargar esta sección."}
        return Response({
            "grupos": grupos,
            "conteos": {nombre: len(grupo["items"]) for nombre, grupo in grupos.items()},
            "limite_monto": str(pyme.limite_monto),
        })
