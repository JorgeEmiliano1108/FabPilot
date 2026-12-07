from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True

    dependencies = [("cuentas", "0003_consolidar_roles"), ("pymes", "0001_initial")]

    operations = [
        migrations.CreateModel(
            name="Conversacion",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("contexto_tipo", models.CharField(max_length=24)),
                ("contexto_id", models.PositiveBigIntegerField()),
                ("estado", models.CharField(choices=[("en_proceso", "En proceso"), ("completo", "Completo"),
                                                     ("incompleto", "Incompleto"), ("cerrada", "Cerrada")],
                                            default="en_proceso", max_length=24)),
                ("traza_id", models.CharField(blank=True, default="", max_length=64)),
                ("creado_en", models.DateTimeField(auto_now_add=True)),
                ("actualizado_en", models.DateTimeField(auto_now=True)),
                ("pyme", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,
                                           related_name="conversaciones", to="pymes.pyme")),
                ("usuario", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,
                                              related_name="+", to="cuentas.usuario")),
            ],
            options={"db_table": "conversaciones_conversacion"},
        ),
        migrations.CreateModel(
            name="MensajeDeConversacion",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("rol", models.CharField(max_length=16)),
                ("contenido", models.TextField(blank=True, default="")),
                ("estado", models.CharField(default="en_proceso", max_length=24)),
                ("citas", models.JSONField(blank=True, default=list)),
                ("traza_id", models.CharField(blank=True, default="", max_length=64)),
                ("creado_en", models.DateTimeField(auto_now_add=True)),
                ("conversacion", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,
                                                   related_name="mensajes", to="conversaciones.conversacion")),
                ("pyme", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,
                                           related_name="mensajes_de_conversacion", to="pymes.pyme")),
            ],
            options={"db_table": "conversaciones_mensaje"},
        ),
    ]
