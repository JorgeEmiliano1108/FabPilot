"""Crea avisos de Mantenimiento sugerido, sin duplicar los no leídos (ADR 0051, ADR 0069).

Con Ficha aprobada, un aviso por tarea próxima o vencida; sin ella, uno por Máquina cuando llega su fecha estimada.
Nunca escribe en otra PYME.
"""
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from aplicaciones.notificaciones.models import Notificacion
from aplicaciones.pymes.models import Pyme

from aplicaciones.mantenimiento.estimacion import estimar
from aplicaciones.mantenimiento.plan import calcular_plan
from aplicaciones.mantenimiento.servicio import ServicioDeMantenimiento


class Command(BaseCommand):
    help = "Genera notificaciones de mantenimiento próximo o vencido, una vez por tarea y fecha."

    @staticmethod
    def _crear(pyme, titulo, cuerpo, referencia):
        with transaction.atomic():
            ya_existe = Notificacion.objects.de(pyme).filter(
                tipo=Notificacion.Tipo.MANTENIMIENTO, leida=False, referencia_id=referencia).exists()
            if ya_existe:
                return 0
            Notificacion.objects.create(pyme=pyme, tipo=Notificacion.Tipo.MANTENIMIENTO,
                                        titulo=titulo, cuerpo=cuerpo, referencia_id=referencia)
            return 1

    def handle(self, *args, **opciones):
        hoy = timezone.localdate()
        creadas = 0
        for pyme in Pyme.objects.all():
            for estimacion in estimar(pyme, hoy=hoy):
                # Con Manual aprobado avisa tarea por tarea, salvo que las fallas pidan revisar antes (ADR 0069).
                if estimacion.tareas_de_ficha and estimacion.prediccion.base != "fallas":
                    creadas += self._por_tarea(pyme, estimacion, hoy)
                    continue
                maquina = estimacion.maquina
                for sugerencia in ServicioDeMantenimiento.sugerencia(estimacion, hoy):
                    creadas += self._crear(pyme, sugerencia.titulo, sugerencia.cuerpo,
                                           f"maquina:{maquina.pk}:{sugerencia.fecha_sugerida.isoformat()}")
        self.stdout.write(f"{creadas} notificaciones de mantenimiento creadas.")

    def _por_tarea(self, pyme, estimacion, hoy) -> int:
        maquina = estimacion.maquina
        plan = calcular_plan(
            maquina_id=maquina.pk, marca=maquina.marca, modelo=maquina.modelo, fecha_compra=maquina.fecha_compra,
            fecha_base=estimacion.fecha_base, tareas=estimacion.tareas_de_ficha, nivel=estimacion.nivel, hoy=hoy)
        creadas = 0
        for tarea in plan.tareas:
            if tarea.estado not in ("proximo", "vencido") or tarea.fecha_sugerida is None:
                continue
            referencia = (f"mantenimiento:{maquina.pk}:{tarea.pagina or 0}:"
                          f"{tarea.fecha_sugerida.isoformat()}:{tarea.estado}")
            creadas += self._crear(
                pyme, f"Mantenimiento sugerido para {maquina.nombre}",
                (f"{tarea.tarea}. Fecha sugerida: {tarea.fecha_sugerida.isoformat()}. "
                 f"Fuente: {tarea.fuente}. El nivel de riesgo no es una probabilidad de falla."),
                referencia)
        return creadas
