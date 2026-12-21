import uuid

from django.db import models

from nucleo_comun.pyme import PymeManager, PymeQuerySet


class Paro(models.Model):
    class Tipo(models.TextChoices):
        PLANIFICADO = "planificado", "Planificado"
        NO_PLANIFICADO = "no_planificado", "No planificado"

    pyme = models.ForeignKey("pymes.Pyme", on_delete=models.PROTECT, related_name="paros")
    maquina = models.ForeignKey("activos.Maquina", on_delete=models.PROTECT, related_name="paros")
    inicio = models.DateTimeField()
    fin = models.DateTimeField(null=True, blank=True)  # sin fin = abierto (RF-05)
    tipo = models.CharField(max_length=14, choices=Tipo.choices)
    causa = models.CharField(max_length=200)
    # RF-13 [propuesto], Matriz §3.3: UUID generado en el dispositivo y dos tiempos.
    uuid_cliente = models.UUIDField(default=uuid.uuid4, unique=True)
    captured_at = models.DateTimeField()
    received_at = models.DateTimeField(auto_now_add=True)
    # Matriz §3.3 (DT-121): llegó con el reloj del dispositivo desfasado; fuera del análisis hasta que R-01 lo confirme.
    requiere_revision = models.BooleanField(default=False)
    registrado_por = models.ForeignKey("cuentas.Usuario", on_delete=models.PROTECT, related_name="+")

    objects = PymeManager()

    @classmethod
    def analizables(cls, pyme: object) -> "PymeQuerySet[Paro]":
        """Los paros que cuentan para indicadores, mantenimiento, informe y asistente."""
        return cls.objects.de(pyme).filter(requiere_revision=False)

    class Meta:
        db_table = "paros_paro"
        constraints = [
            models.CheckConstraint(condition=models.Q(fin__isnull=True) | models.Q(fin__gt=models.F("inicio")), name="paro_fin_posterior_a_inicio"),
        ]
