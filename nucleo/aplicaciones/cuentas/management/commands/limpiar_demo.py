"""Restablece el dataset de demostración en Render (nunca en producción).

Interfaz pequeña: `limpiar_demo()` borra solo la PYME demo y vuelve a sembrar el conjunto
curado. Oculta el orden de borrado por FK, la guarda de entorno y la traza en bitácora.
Se activa solo con `SIMULAR_DEMO=true` y `DEMO_CLAVE`; sin ellos falla cerrado.
"""
import json
import os

from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from aplicaciones.activos.models import Maquina
from aplicaciones.alertas.models import Alerta, Diagnostico, Evidencia
from aplicaciones.bitacora.models import Entrada
from aplicaciones.componentes.models import Componente, Repuesto
from aplicaciones.notificaciones.models import Notificacion
from aplicaciones.ordenes.models import Aprobacion, Borrador
from aplicaciones.paros.models import Paro
from aplicaciones.pymes.models import Pyme

from ...models import Usuario
from .sembrar_demo import EMAIL_TECNICO, PYME_NOMBRE


class Command(BaseCommand):
    help = "Borra los datos acumulados de la demo y re-siembra el conjunto curado. Solo SIMULAR_DEMO=true."

    def add_arguments(self, parser):
        parser.add_argument(
            "--si-crecio", action="store_true",
            help="Solo restablece si hay más Alertas o Notificaciones que el conjunto curado; si no, vuelve a sembrar.",
        )

    @transaction.atomic
    def handle(self, *args, **opciones):
        if not os.environ.get("DEMO_CLAVE"):
            raise CommandError("limpiar_demo: requiere DEMO_CLAVE (falla cerrado).")
        solo_si_crecio = bool(opciones.get("si_crecio"))
        if not solo_si_crecio and os.environ.get("SIMULAR_DEMO") != "true":
            raise CommandError("limpiar_demo: requiere SIMULAR_DEMO=true para un restablecimiento explícito.")
        if solo_si_crecio and not Pyme.objects.exists():
            call_command("sembrar_demo")  # base recién creada: no hay nada que limpiar
            return
        pyme = Pyme.objects.filter(pk=1, nombre=PYME_NOMBRE).first()
        if pyme is None:
            raise CommandError("limpiar_demo: la PYME 1 no es la demo; no se borra nada.")
        correos = set(Usuario.objects.filter(pyme=pyme).values_list("email", flat=True))
        if not correos or not all(c.endswith("@demo.fabpilot.mx") for c in correos):
            raise CommandError("limpiar_demo: hay usuarios no-demo en la PYME 1; no se borra nada.")

        if solo_si_crecio:
            alertas = Alerta.objects.de(pyme).count()
            notificaciones = Notificacion.objects.de(pyme).count()
            if alertas <= 1 and notificaciones <= 2:
                call_command("sembrar_demo")
                self.stdout.write(json.dumps({
                    "evento": "demo_estable", "pyme_id": pyme.pk,
                    "alertas": alertas, "notificaciones": notificaciones}, sort_keys=True))
                return

        conteos = {}
        # Orden por dependencias de FK: nadie queda huérfano y nada ajeno se toca.
        # La bitácora tiene un trigger de solo inserción (RF-11): NO se borra. Usuarios y
        # máquinas tampoco: `sembrar_demo` los reutiliza y la bitácora los referencia.
        for nombre, modelo in (
            ("notificaciones", Notificacion), ("evidencias", Evidencia), ("diagnosticos", Diagnostico),
            ("alertas", Alerta), ("aprobaciones", Aprobacion), ("borradores", Borrador),
            ("paros", Paro), ("repuestos", Repuesto), ("componentes", Componente),
        ):
            conteos[nombre] = modelo.objects.de(pyme).delete()[0] if hasattr(modelo.objects, "de") \
                else modelo.objects.filter(pyme=pyme).delete()[0]

        call_command("sembrar_demo")
        tecnico = Usuario.objects.get(email=EMAIL_TECNICO)
        maquina = Maquina.objects.de(pyme).get(pk=7)
        Entrada.objects.de(pyme).get_or_create(
            accion="Demo restablecida (simulación)",
            defaults={"pyme": pyme, "actor_tipo": Entrada.ActorTipo.PERSONA,
                      "usuario": tecnico, "maquina": maquina, "referencia": "demo:restablecida"},
        )
        self.stdout.write(json.dumps({"evento": "demo_restablecida", "pyme_id": pyme.pk, "borrado": conteos}, sort_keys=True))
