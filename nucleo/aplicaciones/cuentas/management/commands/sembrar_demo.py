"""Siembra de DEMOSTRACIÓN (nunca producción): PYME, máquinas, usuarios y datos mínimos.

Se activa solo con `DEMO_CLAVE` en el entorno. La clave nunca se versiona: Render la
inyecta como variable `sync: false`. Idempotente: reinicios y redespliegues no duplican.
"""
import os
import uuid
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import connection, transaction
from django.db.models import Max, Model
from django.utils import timezone

from aplicaciones.activos.models import Maquina
from aplicaciones.alertas.models import Alerta, Diagnostico, Evidencia, EstadoDiagnostico, TipoEvidencia
from aplicaciones.bitacora.models import Entrada
from aplicaciones.componentes.models import Componente
from aplicaciones.notificaciones.models import Notificacion
from aplicaciones.paros.models import Paro
from aplicaciones.pymes.models import Pyme
from nucleo_comun.roles import Rol

from ...clave_demo import aplicar_clave_demo
from ...models import Usuario

PYME_NOMBRE = "PYME Demo"
EMAIL_TECNICO = "tecnico@demo.fabpilot.mx"
MAQUINAS = ((7, "Torno CNC 03", "Haas", "VF-2", "0.70"),
            (9, "Prensa 200T", "Haas", "VF-2", "0.70"))


def _adelantar_contador(modelo: type[Model]) -> None:
    """La demo fija ids; sin esto el alta de un cliente choca con ellos (409). Basta el permiso USAGE."""
    tope = modelo._base_manager.aggregate(tope=Max("pk"))["tope"] or 0  # de todas las PYMES
    with connection.cursor() as c:
        c.execute("SELECT pg_get_serial_sequence(%s, 'id')", [modelo._meta.db_table])
        secuencia = c.fetchone()[0]
        siguiente = 0
        while siguiente < tope:
            c.execute("SELECT nextval(%s)", [secuencia])
            siguiente = c.fetchone()[0]


class Command(BaseCommand):
    help = "Siembra la demo en Render/Podman. Sin DEMO_CLAVE no hace nada."

    @transaction.atomic
    def handle(self, *args, **opciones):
        clave = os.environ.get("DEMO_CLAVE")
        if not clave:
            self.stdout.write("sembrar_demo: sin DEMO_CLAVE; nada que hacer.")
            return

        pyme, _ = Pyme.objects.get_or_create(
            pk=1, defaults={"nombre": PYME_NOMBRE})
        tecnico = self._usuario(EMAIL_TECNICO, "Técnico Demo", Rol.TECNICO, pyme, clave)

        maquinas = []
        for pk, nombre, marca, modelo, umbral in MAQUINAS:
            maquina, _ = Maquina.objects.de(pyme).get_or_create(
                pk=pk, defaults={"pyme": pyme, "nombre": nombre, "marca": marca,
                                 "modelo": modelo, "umbral": umbral})
            maquinas.append(maquina)
        for modelo in (Pyme, Maquina):
            _adelantar_contador(modelo)
        # ADR 0069: sin estos datos la demo no enseña fechas ni costos. No pisa lo que ya se anotó.
        for maquina in maquinas:
            maquina.fecha_compra = maquina.fecha_compra or timezone.localdate() - timedelta(days=400)
            maquina.costo_hora_paro = maquina.costo_hora_paro or Decimal("800.00")
            maquina.save(update_fields=["fecha_compra", "costo_hora_paro"])
        # Una falla ya cerrada, para que haya con qué estimar la duración de un paro.
        hace_un_mes = timezone.now() - timedelta(days=30)
        Paro.objects.de(pyme).get_or_create(
            uuid_cliente=uuid.uuid5(uuid.NAMESPACE_DNS, "fabpilot-demo-paro-cerrado"),
            defaults={"pyme": pyme, "maquina": maquinas[0], "inicio": hace_un_mes,
                      "fin": hace_un_mes + timedelta(hours=3), "captured_at": hace_un_mes,
                      "tipo": Paro.Tipo.NO_PLANIFICADO, "causa": "Banda rota (simulación)", "registrado_por": tecnico})

        hoy = timezone.localdate()
        Componente.objects.de(pyme).get_or_create(
            nombre="Husillo",
            defaults={"pyme": pyme, "tipo": "mecanico", "fuente": "Catálogo semilla",
                      "url_oficial": "https://www.haascnc.com/", "fecha_verificacion": hoy,
                      "aprobado": True, "aprobado_por": tecnico, "aprobado_en": timezone.now()})
        inicio = timezone.now() - timedelta(hours=2)
        paro, _ = Paro.objects.de(pyme).get_or_create(
            uuid_cliente=uuid.uuid5(uuid.NAMESPACE_DNS, "fabpilot-demo-paro-1"),
            defaults={"pyme": pyme, "maquina": maquinas[0], "inicio": inicio,
                      "captured_at": inicio, "tipo": Paro.Tipo.NO_PLANIFICADO,
                      "causa": "Ruido anormal en husillo (simulación)", "registrado_por": tecnico})
        # Demo consultable (ADR 0040): una Alerta con su Diagnóstico y Evidencia citada.
        # C-05 crea su propia Alerta después; si ya existe, se le adosa el Diagnóstico sin duplicar.
        alerta = Alerta.objects.de(pyme).filter(maquina=maquinas[0], umbral=Decimal("0.70")).first()
        if alerta is None:
            alerta = Alerta.objects.create(
                pyme=pyme, maquina=maquinas[0], puntaje=Decimal("0.85"), umbral=Decimal("0.70"))
        diagnostico, _ = Diagnostico.objects.de(pyme).get_or_create(
            alerta=alerta,
            defaults={
                "pyme": pyme,
                "estado": EstadoDiagnostico.COMPLETO,
                "causa_probable": "Ruido anormal en el husillo con vibración en aumento (simulación).",
                "traza_id": "traza-demo-0001",
            })
        Evidencia.objects.de(pyme).get_or_create(
            pyme=pyme, diagnostico=diagnostico, tipo=TipoEvidencia.LECTURA, referencia="L-20481")
        Evidencia.objects.de(pyme).get_or_create(
            pyme=pyme, diagnostico=diagnostico, tipo=TipoEvidencia.PARO, referencia=f"P-{paro.pk}")

        # Dataset curado (2026-11-29): una notificación por tipo para que la campana
        # muestre tanto una Alerta como un Mantenimiento sugerido (RF-12 y RF-19).
        if not Notificacion.objects.de(pyme).filter(tipo=Notificacion.Tipo.ALERTA).exists():
            Notificacion.objects.create(
                pyme=pyme, tipo=Notificacion.Tipo.ALERTA,
                titulo="Alerta en Torno CNC 03 (simulación)",
                cuerpo="La máquina superó su umbral de riesgo.", referencia_id=f"alerta:{alerta.pk}")
        if not Notificacion.objects.de(pyme).filter(tipo=Notificacion.Tipo.MANTENIMIENTO).exists():
            Notificacion.objects.create(
                pyme=pyme, tipo=Notificacion.Tipo.MANTENIMIENTO,
                titulo="Mantenimiento sugerido (simulación)",
                cuerpo="Revisión por intervalo desde la fecha de compra.", referencia_id="maquina:7:mantenimiento")

        Entrada.objects.de(pyme).get_or_create(
            accion="Revisión inicial de la demo",
            defaults={"pyme": pyme, "actor_tipo": Entrada.ActorTipo.PERSONA, "usuario": tecnico,
                      "maquina": maquinas[0], "referencia": "maquina:7"})
        self.stdout.write(self.style.SUCCESS(
            f"sembrar_demo: PYME {pyme.pk}, máquinas 7/9, {EMAIL_TECNICO} listo."))

    def _usuario(self, email, nombre, rol, pyme, clave):
        usuario, creado = Usuario.objects.get_or_create(
            email=email, defaults={"nombre": nombre, "rol": rol, "pyme": pyme})
        aplicar_clave_demo(usuario, clave)
        if creado:
            self.stdout.write(f"sembrar_demo: creado {email} ({rol})")
        return usuario
