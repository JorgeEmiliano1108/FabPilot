"""Pasos previos a atender en Render, en un solo proceso (ADR 0040).

`migrate` y el Administrador de la demo son imprescindibles; el resto avisa y deja seguir. Lo de la demo solo
existe con `DEMO_CLAVE`: un despliegue con clientes arranca sin cuentas ni datos de demostración.
"""
from typing import Any

from django.core.management import call_command
from django.core.management.base import BaseCommand

from nucleo_comun.entorno import leer, leer_bool

from ...clave_demo import VARIABLE_DE_RECUPERACION


class Command(BaseCommand):
    help = "Migra y prepara la demo antes de que el servicio atienda."

    def handle(self, *args: Any, **opciones: Any) -> None:
        call_command("migrate", interactive=False)
        if leer("DEMO_CLAVE", ""):
            if leer_bool(VARIABLE_DE_RECUPERACION):
                self.stderr.write(f"AVISO: cada arranque restablece las claves de la demo; quita {VARIABLE_DE_RECUPERACION}")
            call_command("crear_administrador")
            # Antes de los avisos: las máquinas sembradas tienen que existir al generarlos.
            self._accesorio("depurar_usuarios_demo")  # ADR 0068: falla cerrado ante una cuenta no demo
            self._accesorio("limpiar_demo", si_crecio=True)
        # DT-144: sin Administrador nadie puede dar de alta nada; si las variables no sirven, el arranque falla.
        call_command("crear_primer_administrador")
        self._accesorio("generar_notificaciones_mantenimiento")

    def _accesorio(self, nombre: str, **opciones: Any) -> None:
        try:
            call_command(nombre, **opciones)
        except Exception as error:  # la demo o la campana no justifican dejar el servicio caído
            self.stderr.write(f"AVISO: falló {nombre}: {error}")
