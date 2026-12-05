"""Crea avisos de Mantenimiento sugerido, sin duplicar los no leídos.

Con Ficha aprobada usa el Plan de mantenimiento (ADR 0051), una notificación por
tarea próxima o vencida. Sin conocimiento aprobado conserva el comportamiento
anterior: una sugerencia por Máquina desde `fecha_compra`, etiquetada como
intervalo por defecto. Nunca escribe en otra PYME.
"""
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from aplicaciones.activos.models import Maquina
from aplicaciones.componentes.models import FichaDeModelo
from aplicaciones.notificaciones.models import Notificacion
from aplicaciones.pymes.models import Pyme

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
        servicio = ServicioDeMantenimiento()
        creadas = 0
        for pyme in Pyme.objects.all():
            for maquina in Maquina.objects.de(pyme):
                ficha = None
                if maquina.marca and maquina.modelo:
                    ficha = (FichaDeModelo.objects.de(pyme)
                             .filter(marca=maquina.marca, modelo=maquina.modelo, aprobado=True, activo=True).first())
                if ficha is None:
                    for sugerencia in servicio.notificacionesPara(maquina, ahora=timezone.now()):
                        creadas += self._crear(
                            pyme, sugerencia.titulo,
                            f"{sugerencia.cuerpo} Intervalo por defecto, sin Manual aprobado.",
                            f"maquina:{maquina.pk}:{sugerencia.fecha_sugerida.isoformat()}",
                        )
                    continue
                plan = calcular_plan(
                    maquina_id=maquina.pk, marca=maquina.marca, modelo=maquina.modelo,
                    fecha_compra=maquina.fecha_compra, fecha_base=servicio._fecha_base(maquina),
                    tareas=list(ficha.mantenimiento or []), nivel=servicio._nivel_de_riesgo(maquina),
                )
                for tarea in plan.tareas:
                    if tarea.estado not in ("proximo", "vencido") or tarea.fecha_sugerida is None:
                        continue
                    hito = "proximo" if tarea.estado == "proximo" else "vencido"
                    referencia = (f"mantenimiento:{maquina.pk}:{tarea.pagina or 0}:"
                                  f"{tarea.fecha_sugerida.isoformat()}:{hito}")
                    creadas += self._crear(
                        pyme, f"Mantenimiento sugerido para {maquina.nombre}",
                        (f"{tarea.tarea}. Fecha sugerida: {tarea.fecha_sugerida.isoformat()}. "
                         f"Fuente: {tarea.fuente}. El nivel de riesgo no es una probabilidad de falla."),
                        referencia,
                    )
        self.stdout.write(f"{creadas} notificaciones de mantenimiento creadas.")
