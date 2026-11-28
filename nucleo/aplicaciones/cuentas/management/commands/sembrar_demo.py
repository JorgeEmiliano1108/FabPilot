"""Siembra de DEMOSTRACIÓN (nunca producción): PYME, máquinas, usuarios y datos mínimos.

Se activa solo con `DEMO_CLAVE` en el entorno. La clave nunca se versiona: Render la
inyecta como variable `sync: false`. Idempotente: reinicios y redespliegues no duplican.
"""
import os
import uuid
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from aplicaciones.activos.models import Maquina
from aplicaciones.bitacora.models import Entrada
from aplicaciones.componentes.models import Componente, Repuesto
from aplicaciones.ordenes.models import Borrador
from aplicaciones.paros.models import Paro
from aplicaciones.pymes.models import Pyme
from nucleo_comun.roles import Rol

from ...models import Usuario

PYME_NOMBRE = "PYME Demo"
EMAIL_TECNICO = "tecnico@demo.fabpilot.mx"
EMAIL_ADMIN = "admin@demo.fabpilot.mx"
MAQUINAS = ((7, "Torno CNC 03", "Haas", "VF-2", "0.70"),
            (9, "Prensa 200T", "Haas", "VF-2", "0.70"))


class Command(BaseCommand):
    help = "Siembra la demo en Render/Podman. Sin DEMO_CLAVE no hace nada."

    @transaction.atomic
    def handle(self, *args, **opciones):
        clave = os.environ.get("DEMO_CLAVE")
        if not clave:
            self.stdout.write("sembrar_demo: sin DEMO_CLAVE; nada que hacer.")
            return

        pyme, _ = Pyme.objects.get_or_create(
            pk=1, defaults={"nombre": PYME_NOMBRE, "limite_monto": "20000.00"})
        tecnico = self._usuario(EMAIL_TECNICO, "Técnico Demo", Rol.TECNICO, pyme, clave)
        admin = self._usuario(EMAIL_ADMIN, "Administrador Demo", Rol.ADMIN, pyme, clave)

        maquinas = []
        for pk, nombre, marca, modelo, umbral in MAQUINAS:
            maquina, _ = Maquina.objects.de(pyme).get_or_create(
                pk=pk, defaults={"pyme": pyme, "nombre": nombre, "marca": marca,
                                 "modelo": modelo, "umbral": umbral})
            maquinas.append(maquina)

        hoy = timezone.localdate()
        Componente.objects.de(pyme).get_or_create(
            nombre="Husillo",
            defaults={"pyme": pyme, "tipo": "mecanico", "fuente": "Catálogo semilla",
                      "url_oficial": "https://www.haascnc.com/", "fecha_verificacion": hoy,
                      "aprobado": True, "aprobado_por": admin, "aprobado_en": timezone.now()})
        repuesto, _ = Repuesto.objects.de(pyme).get_or_create(
            nombre="Rodamiento de husillo",
            defaults={"pyme": pyme, "precio": "1850.00", "fuente": "Catálogo semilla",
                      "url_oficial": "https://www.haascnc.com/", "fecha_verificacion": hoy,
                      "aprobado": True, "aprobado_por": admin, "aprobado_en": timezone.now()})

        inicio = timezone.now() - timedelta(hours=2)
        Paro.objects.de(pyme).get_or_create(
            uuid_cliente=uuid.uuid5(uuid.NAMESPACE_DNS, "fabpilot-demo-paro-1"),
            defaults={"pyme": pyme, "maquina": maquinas[0], "inicio": inicio,
                      "captured_at": inicio, "tipo": Paro.Tipo.NO_PLANIFICADO,
                      "causa": "Ruido anormal en husillo (simulación)", "registrado_por": tecnico})
        Borrador.objects.de(pyme).get_or_create(
            descripcion="Sustituir rodamiento de husillo (simulación)",
            defaults={"pyme": pyme, "maquina": maquinas[0], "repuesto": repuesto,
                      "cantidad": 1, "monto": "1850.00", "creado_por_tipo": "persona",
                      "creado_por": str(admin.pk)})
        Entrada.objects.de(pyme).get_or_create(
            accion="Revisión inicial de la demo",
            defaults={"pyme": pyme, "actor_tipo": Entrada.ActorTipo.PERSONA, "usuario": tecnico,
                      "maquina": maquinas[0], "referencia": "maquina:7"})
        self.stdout.write(self.style.SUCCESS(
            f"sembrar_demo: PYME {pyme.pk}, máquinas 7/9, usuarios {EMAIL_TECNICO} y {EMAIL_ADMIN} listos."))

    def _usuario(self, email, nombre, rol, pyme, clave):
        usuario, creado = Usuario.objects.get_or_create(
            email=email, defaults={"nombre": nombre, "rol": rol, "pyme": pyme})
        usuario.set_password(clave)
        usuario.save(update_fields=["password"])
        if creado:
            self.stdout.write(f"sembrar_demo: creado {email} ({rol})")
        return usuario
