"""S8/S9 · Pago de prueba en Stripe sandbox (ADR 0046/0053)."""
from django.db import models

from nucleo_comun.pyme import PymeManager


class PagoDePrueba(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        PAGADO = "pagado", "Pagado"
        FALLIDO = "fallido", "Fallido"
        CANCELADO = "cancelado", "Cancelado"
        EXPIRADO = "expirado", "Expirado"

    pyme = models.ForeignKey("pymes.Pyme", on_delete=models.PROTECT, related_name="pagos")
    borrador = models.OneToOneField("ordenes.Borrador", on_delete=models.PROTECT, related_name="pago")
    creado_por = models.ForeignKey("cuentas.Usuario", on_delete=models.PROTECT, related_name="+")
    estado = models.CharField(max_length=16, choices=Estado.choices, default=Estado.PENDIENTE)
    importe_centavos = models.PositiveBigIntegerField()
    moneda = models.CharField(max_length=8, default="mxn")
    idempotency_key = models.CharField(max_length=120, unique=True)
    checkout_session_id = models.CharField(max_length=120, blank=True, default="")
    checkout_url = models.URLField(max_length=500, blank=True, default="")
    payment_intent_id = models.CharField(max_length=120, blank=True, default="")
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    objects = PymeManager()

    class Meta:
        db_table = "pagos_pagodeprueba"


class EventoStripe(models.Model):
    event_id = models.CharField(max_length=120, unique=True)
    recibido_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "pagos_eventostripe"
