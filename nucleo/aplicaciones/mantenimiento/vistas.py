"""S4 · Plan de mantenimiento por Máquina (ADR 0051). Solo lectura, PYME del token."""
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from aplicaciones.activos import cliente_telemetria
from aplicaciones.activos.models import Maquina
from aplicaciones.activos.modo import modo_de
from aplicaciones.alertas.models import Alerta
from aplicaciones.componentes.models import FichaDeModelo
from nucleo_comun.permisos import RolPermitido
from nucleo_comun.roles import Rol

from .plan import calcular_plan
from .servicio import ServicioDeMantenimiento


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
        ficha = None
        if maquina.marca and maquina.modelo:
            ficha = (FichaDeModelo.objects.de(pyme)
                     .filter(marca=maquina.marca, modelo=maquina.modelo, aprobado=True, activo=True).first())
        servicio = ServicioDeMantenimiento()
        ultima_lectura = cliente_telemetria.ultimas(pyme.pk).get(maquina.pk)
        plan = calcular_plan(
            maquina_id=maquina.pk, marca=maquina.marca, modelo=maquina.modelo,
            fecha_compra=maquina.fecha_compra, fecha_base=servicio._fecha_base(maquina),
            tareas=list(ficha.mantenimiento or []) if ficha else [],
            nivel=servicio._nivel_de_riesgo(maquina),
            intervalo_por_defecto=servicio.intervalo(),
        )
        modo = modo_de(ultima_lectura, tiene_alerta=Alerta.objects.de(pyme).filter(maquina=maquina).exists())
        return Response({
            "maquina_id": plan.maquina_id,
            "maquina": maquina.nombre,
            "marca": plan.marca, "modelo": plan.modelo,
            "fecha_compra": plan.fecha_compra.isoformat() if plan.fecha_compra else None,
            # ADR 0062: en Modo Básico no se evaluó nada; decir «bajo» sería inventarlo.
            "nivel_de_riesgo": "sin_dato" if modo == "basico" else plan.nivel_de_riesgo,
            "modo": modo,
            "conocimiento_aprobado": ficha is not None,
            "estado_general": plan.estado_general,
            "tareas": [{
                "tarea": t.tarea, "cada_cuanto": t.cada_cuanto,
                "fecha_sugerida": t.fecha_sugerida.isoformat() if t.fecha_sugerida else None,
                "estado": t.estado, "fuente": t.fuente, "pagina": t.pagina,
                "documento_id": t.documento_id, "hash_contenido": t.hash_contenido, "origen": t.origen,
            } for t in plan.tareas],
        })
