from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True

    dependencies = [("cuentas", "0003_consolidar_roles"), ("ordenes", "0002_borrador_alerta_borrador_repuesto_and_more"),
                    ("pymes", "0001_initial")]

    operations = [
        migrations.CreateModel(
            name="PagoDePrueba",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("estado", models.CharField(choices=[("pendiente", "Pendiente"), ("pagado", "Pagado"),
                                                     ("fallido", "Fallido"), ("cancelado", "Cancelado"),
                                                     ("expirado", "Expirado")], default="pendiente", max_length=16)),
                ("importe_centavos", models.PositiveBigIntegerField()),
                ("moneda", models.CharField(default="mxn", max_length=8)),
                ("idempotency_key", models.CharField(max_length=120, unique=True)),
                ("checkout_session_id", models.CharField(blank=True, default="", max_length=120)),
                ("checkout_url", models.URLField(blank=True, default="", max_length=500)),
                ("payment_intent_id", models.CharField(blank=True, default="", max_length=120)),
                ("creado_en", models.DateTimeField(auto_now_add=True)),
                ("actualizado_en", models.DateTimeField(auto_now=True)),
                ("borrador", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT,
                                                  related_name="pago", to="ordenes.borrador")),
                ("creado_por", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,
                                                 related_name="+", to="cuentas.usuario")),
                ("pyme", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,
                                           related_name="pagos", to="pymes.pyme")),
            ],
            options={"db_table": "pagos_pagodeprueba"},
        ),
        migrations.CreateModel(
            name="EventoStripe",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("event_id", models.CharField(max_length=120, unique=True)),
                ("recibido_en", models.DateTimeField(auto_now_add=True)),
            ],
            options={"db_table": "pagos_eventostripe"},
        ),
    ]
