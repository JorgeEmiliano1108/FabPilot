"""S4 · Plan de mantenimiento por Máquina (ADR 0051). Solo lectura, PYME del token."""
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from aplicaciones.activos import cliente_telemetria
from aplicaciones.activos.models import Maquina
from aplicaciones.activos.modo import modo_de
from nucleo_comun.permisos import RolPermitido
from nucleo_comun.roles import Rol

from .estimacion import Estimacion, estimar
from .plan import calcular_plan
from .riesgo import intervalo


def _fila(estimacion: Estimacion) -> dict:
    maquina, p = estimacion.maquina, estimacion.prediccion
    texto = lambda valor: None if valor is None else str(valor)
    return {
        "id": maquina.pk, "nombre": maquina.nombre,
        "fecha_compra": texto(maquina.fecha_compra), "costo_hora_paro": texto(maquina.costo_hora_paro),
        "fecha": texto(p.fecha), "base": p.base, "estado": p.estado,
        "horas_estimadas": texto(p.horas_estimadas), "costo_estimado": texto(p.costo_estimado), "faltan": p.faltan,
    }


class MantenimientoVista(APIView):
    """Qué revisar primero y cuánto cuesta su paro (ADR 0069). Determinista y sin escrituras."""
    permission_classes = [RolPermitido]
    action = "list"
    roles_por_accion = {"list": {Rol.TECNICO}}

    @extend_schema(responses={200: None}, summary="Mantenimiento de las Máquinas, primero lo más próximo")
    def get(self, request):
        return Response({"maquinas": [_fila(e) for e in estimar(request.user.pyme)]})


class PlanDeMantenimientoVista(APIView):
    """Detalle del plan. No escribe: el cálculo es determinista.

    Con Ficha aprobada usa sus tareas (ADR 0051). Sin Ficha, el Modo Básico (ADR 0062) devuelve
    una tarea de revisión general a partir de `fecha_compra`; nunca un plan vacío.
    """
    permission_classes = [RolPermitido]
    action = "retrieve"
    roles_por_accion = {"retrieve": {Rol.TECNICO}}

    @extend_schema(responses={200: None}, summary="Plan de mantenimiento de una Máquina")
    def get(self, request, maquina_id):
        pyme = request.user.pyme
        maquina = get_object_or_404(Maquina.objects.de(pyme), pk=maquina_id)
        estimacion, = estimar(pyme, maquinas=[maquina])
        plan = calcular_plan(
            maquina_id=maquina.pk, marca=maquina.marca, modelo=maquina.modelo,
            fecha_compra=maquina.fecha_compra, fecha_base=estimacion.fecha_base,
            tareas=estimacion.tareas_de_ficha, nivel=estimacion.nivel, intervalo_por_defecto=intervalo(),
        )
        modo = modo_de(cliente_telemetria.ultimas(pyme.pk).get(maquina.pk), tiene_alerta=estimacion.tiene_alerta)
        return Response({
            "maquina_id": plan.maquina_id,
            "maquina": maquina.nombre,
            "marca": plan.marca, "modelo": plan.modelo,
            "fecha_compra": plan.fecha_compra.isoformat() if plan.fecha_compra else None,
            # ADR 0062: en Modo Básico no se evaluó nada; decir «bajo» sería inventarlo.
            "nivel_de_riesgo": "sin_dato" if modo == "basico" else plan.nivel_de_riesgo,
            "modo": modo,
            "estimacion": _fila(estimacion),
            "conocimiento_aprobado": bool(estimacion.tareas_de_ficha),
            "estado_general": plan.estado_general,
            "tareas": [{
                "tarea": t.tarea, "cada_cuanto": t.cada_cuanto,
                "fecha_sugerida": t.fecha_sugerida.isoformat() if t.fecha_sugerida else None,
                "estado": t.estado, "fuente": t.fuente, "pagina": t.pagina,
                "documento_id": t.documento_id, "hash_contenido": t.hash_contenido, "origen": t.origen,
            } for t in plan.tareas],
        })
