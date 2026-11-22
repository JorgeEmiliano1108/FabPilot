"""Siembra la demo con datos ficticios y consultables (P2 a P6).

Idempotente: se puede ejecutar las veces que haga falta y los conteos no cambian. `--reset` borra primero los datos de la
PYME de demostración. No usa ni toca datos de una PYME real.

Uso:
    python manage.py sembrar_demo
    python manage.py sembrar_demo --reset
"""
import uuid
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from aplicaciones.activos.models import Maquina
from aplicaciones.alertas.models import Alerta, Diagnostico, Evidencia, Repuesto
from aplicaciones.cuentas.models import Usuario
from aplicaciones.ordenes.models import Aprobacion, Borrador
from aplicaciones.paros.models import Paro
from aplicaciones.pymes.models import Pyme
from nucleo_comun.roles import Rol

PYME = "Metalmecánica del Bajío S.A. de C.V."
CLAVE_DEMO = "DemoFabPilot2026!"
ESPACIO = uuid.UUID("6f2c1f0e-6a0e-4a45-9d8a-6a3a3f2c9b11")


def cuando(dias=0, horas=0):
    return timezone.now() - timedelta(days=dias, hours=horas)


class Command(BaseCommand):
    help = "Siembra datos ficticios idempotentes para la demo de FabPilot."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Borra los datos de la PYME de demostración antes de sembrar.")

    @transaction.atomic
    def handle(self, *args, **opciones):
        if opciones["reset"]:
            self._borrar()
        pyme = Pyme.objects.update_or_create(nombre=PYME, defaults={"limite_monto": Decimal("20000.00")})[0]

        usuarios = self._usuarios(pyme)
        maquinas = self._maquinas(pyme)
        repuestos = self._repuestos(pyme, usuarios["laura"])
        alertas = self._alertas(pyme, maquinas, repuestos, usuarios)
        self._paros(pyme, maquinas, usuarios)
        self._borradores(pyme, maquinas, repuestos, alertas, usuarios)

        self.stdout.write(self.style.SUCCESS(
            f"Demo lista: {PYME}. Usuarios: laura.rios@demo.mx y marco.diaz@demo.mx; contraseña {CLAVE_DEMO}"
        ))

    def _borrar(self):
        def de(modelo):
            return modelo.objects.sin_filtro_de_pyme().filter(pyme__nombre=PYME)

        for modelo in (Aprobacion, Borrador, Evidencia, Diagnostico, Alerta, Paro, Repuesto, Maquina):
            de(modelo).delete()
        Usuario.objects.filter(pyme__nombre=PYME).delete()
        Pyme.objects.filter(nombre=PYME).delete()

    def _usuarios(self, pyme):
        datos = {
            "laura": ("laura.rios@demo.mx", "Laura Ríos", Rol.ADMIN),
            "marco": ("marco.diaz@demo.mx", "Marco Díaz", Rol.TECNICO),
            "ivan": ("ivan.soto@demo.mx", "Iván Soto", Rol.ADMIN),
        }
        usuarios = {}
        for clave, (correo, nombre, rol) in datos.items():
            usuario, _ = Usuario.objects.update_or_create(
                email=correo, defaults={"nombre": nombre, "rol": rol, "pyme": pyme, "is_active": True},
            )
            usuario.set_password(CLAVE_DEMO)
            usuario.save(update_fields=["password"])
            usuarios[clave] = usuario
        return usuarios

    def _maquinas(self, pyme):
        datos = {
            "torno": ("Torno CNC 03", Decimal("0.70"), Decimal("0.82")),
            "prensa": ("Prensa hidráulica 02", Decimal("0.75"), Decimal("0.58")),
            "fresadora": ("Fresadora 05", Decimal("0.65"), Decimal("0.31")),
        }
        return {
            clave: Maquina.objects.sin_filtro_de_pyme().update_or_create(
                pyme=pyme, nombre=nombre, defaults={"umbral": umbral, "puntaje_riesgo": puntaje},
            )[0]
            for clave, (nombre, umbral, puntaje) in datos.items()
        }

    def _repuestos(self, pyme, usuario):
        datos = {
            "rodamiento": ("R-6205", "Rodamiento 6205-2RS", Decimal("1250.00")),
            "banda": ("R-B75", "Banda trapezoidal B-75", Decimal("480.00")),
            "sellos": ("R-SKIT", "Kit de sellos hidráulicos", Decimal("890.00")),
            "sensor": ("R-SV1", "Sensor de vibración", Decimal("2450.00")),
        }
        return {
            clave: Repuesto.objects.sin_filtro_de_pyme().update_or_create(
                pyme=pyme, codigo=codigo,
                defaults={"nombre": nombre, "precio": precio, "creado_por_tipo": "persona", "creado_por": str(usuario.pk)},
            )[0]
            for clave, (codigo, nombre, precio) in datos.items()
        }

    def _alertas(self, pyme, maquinas, repuestos, usuarios):
        laura = usuarios["laura"]
        datos = [
            dict(
                clave="torno", codigo="A-001", maquina=maquinas["torno"], puntaje=Decimal("0.82"), estado=Alerta.Estado.COMPLETA,
                fecha=cuando(dias=2, horas=3), repuesto=repuestos["rodamiento"], cantidad=2,
                causa="Desgaste del rodamiento del husillo",
                evidencias=[("lectura", "L-20481", "Vibración de 4.2 mm/s en el husillo, por encima del umbral de 3.5 mm/s."),
                            ("paro", "P-318", "Paro no planificado de 3.5 h por ruido y vibración en el husillo.")],
            ),
            dict(
                clave="prensa", codigo="A-002", maquina=maquinas["prensa"], puntaje=Decimal("0.58"), estado=Alerta.Estado.COMPLETA,
                fecha=cuando(dias=6), repuesto=repuestos["sellos"], cantidad=1,
                causa="Temperatura del aceite por encima del rango normal",
                evidencias=[("lectura", "L-20502", "Temperatura de aceite de 78 °C; el rango normal es 45 a 65 °C."),
                            ("paro", "P-321", "Paro no planificado de 2.0 h por sobrecalentamiento.")],
            ),
            dict(
                clave="fresadora", codigo="A-003", maquina=maquinas["fresadora"], puntaje=Decimal("0.31"), estado=Alerta.Estado.SIN_EVIDENCIA,
                fecha=cuando(dias=10), repuesto=None, cantidad=1,
                causa="No hay datos suficientes para explicar esta alerta",
                evidencias=[],
            ),
            dict(
                clave="torno-vieja", codigo="A-004", maquina=maquinas["torno"], puntaje=Decimal("0.66"), estado=Alerta.Estado.COMPLETA,
                fecha=cuando(dias=45), repuesto=repuestos["banda"], cantidad=1,
                causa="Desgaste de la banda de transmisión",
                evidencias=[("lectura", "L-19880", "Deslizamiento de la banda en el arranque.")],
            ),
        ]
        alertas = {}
        for d in datos:
            alerta, _ = Alerta.objects.sin_filtro_de_pyme().update_or_create(
                pyme=pyme, codigo=d["codigo"],
                defaults=dict(maquina=d["maquina"], fecha=d["fecha"], puntaje=d["puntaje"], umbral=d["maquina"].umbral,
                              estado=d["estado"], repuesto_sugerido=d["repuesto"], cantidad_sugerida=d["cantidad"],
                              creado_por_tipo="persona", creado_por=str(laura.pk)),
            )
            Diagnostico.objects.sin_filtro_de_pyme().update_or_create(
                pyme=pyme, alerta=alerta,
                defaults={"causa_probable": d["causa"], "estado": d["estado"], "creado_por_tipo": "persona", "creado_por": str(laura.pk)},
            )
            for tipo, referencia, detalle in d["evidencias"]:
                Evidencia.objects.sin_filtro_de_pyme().update_or_create(
                    pyme=pyme, alerta=alerta, referencia=referencia,
                    defaults={"tipo": tipo, "detalle": detalle, "creado_por_tipo": "cuenta_de_servicio", "creado_por": "SA-03"},
                )
            alertas[d["clave"]] = alerta
        return alertas

    def _paros(self, pyme, maquinas, usuarios):
        marco, laura = usuarios["marco"], usuarios["laura"]
        datos = [
            ("torno-1", maquinas["torno"], 2, 3.5, Paro.Tipo.NO_PLANIFICADO, "Desgaste del rodamiento del husillo", marco),
            ("prensa-1", maquinas["prensa"], 6, 2.0, Paro.Tipo.NO_PLANIFICADO, "Temperatura alta del aceite", marco),
            ("fresadora-1", maquinas["fresadora"], 10, 1.5, Paro.Tipo.NO_PLANIFICADO, "Atasco de viruta", marco),
            ("torno-plan", maquinas["torno"], 18, 6.0, Paro.Tipo.PLANIFICADO, "Cambio de herramienta programado", laura),
            ("prensa-2", maquinas["prensa"], 35, 4.0, Paro.Tipo.NO_PLANIFICADO, "Fuga en el cilindro hidráulico", marco),
            ("torno-2", maquinas["torno"], 40, 3.0, Paro.Tipo.NO_PLANIFICADO, "Vibración del husillo", marco),
            ("fresadora-2", maquinas["fresadora"], 70, 2.5, Paro.Tipo.NO_PLANIFICADO, "Falla del variador", marco),
        ]
        for clave, maquina, dias, horas, tipo, causa, usuario in datos:
            inicio = cuando(dias=dias, horas=horas)
            Paro.objects.sin_filtro_de_pyme().update_or_create(
                uuid_cliente=uuid.uuid5(ESPACIO, clave),
                defaults=dict(pyme=pyme, maquina=maquina, inicio=inicio, fin=cuando(dias=dias),
                              tipo=tipo, causa=causa, captured_at=inicio, registrado_por=usuario),
            )

    def _borradores(self, pyme, maquinas, repuestos, alertas, usuarios):
        laura = usuarios["laura"]
        datos = [
            ("rodamiento", alertas["torno"], maquinas["torno"], repuestos["rodamiento"], "Rodamiento 6205-2RS", 2, Decimal("2500.00"), "pendiente", False, cuando(dias=2, horas=2)),
            ("sellos", alertas["prensa"], maquinas["prensa"], repuestos["sellos"], "Kit de sellos hidráulicos", 1, Decimal("890.00"), "pendiente", False, cuando(dias=5, horas=23)),
            ("banda", alertas["torno-vieja"], maquinas["torno"], repuestos["banda"], "Banda trapezoidal B-75", 1, Decimal("480.00"), "aprobado", False, cuando(dias=44)),
            ("sensor", None, maquinas["fresadora"], repuestos["sensor"], "Sensor de vibración", 1, Decimal("2450.00"), "aprobado", True, cuando(dias=30)),
        ]
        for clave, alerta, maquina, repuesto, descripcion, cantidad, monto, estado, editado, creado in datos:
            borrador, _ = Borrador.objects.sin_filtro_de_pyme().update_or_create(
                pyme=pyme, maquina=maquina, descripcion=descripcion,
                defaults=dict(alerta=alerta, repuesto=repuesto, cantidad=cantidad, monto=monto, estado=estado,
                              editado=editado, creado_por_tipo="cuenta_de_servicio", creado_por="SA-02"),
            )
            # `creado_en` es auto_now_add: se ajusta después para que la demo tenga antigüedad creíble.
            Borrador.objects.sin_filtro_de_pyme().filter(pk=borrador.pk).update(creado_en=creado)
            if estado == "aprobado":
                Aprobacion.objects.sin_filtro_de_pyme().get_or_create(
                    borrador=borrador,
                    defaults=dict(pyme=pyme, resultado=estado, creado_por_tipo="persona", creado_por=str(laura.pk)),
                )
