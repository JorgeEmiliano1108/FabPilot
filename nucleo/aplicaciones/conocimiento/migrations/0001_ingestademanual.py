from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("cuentas", "0003_consolidar_roles"),
        ("pymes", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="IngestaDeManual",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("url", models.URLField(max_length=500)),
                ("marca", models.CharField(max_length=80)),
                ("modelo", models.CharField(max_length=80)),
                ("estado", models.CharField(choices=[("en_cola", "En cola"), ("extrayendo", "Extrayendo"),
                                                     ("pendiente_de_revision", "Pendiente de revisión"),
                                                     ("aprobada", "Aprobada"), ("rechazada", "Rechazada"),
                                                     ("fallida", "Fallida")], default="en_cola", max_length=24)),
                ("fuente", models.CharField(blank=True, default="", max_length=120)),
                ("markdown", models.TextField(blank=True, default="")),
                ("hash_contenido", models.CharField(blank=True, default="", max_length=64)),
                ("paginas", models.PositiveIntegerField(default=0)),
                ("metadatos", models.JSONField(blank=True, default=dict)),
                ("documento_id", models.PositiveBigIntegerField(blank=True, null=True)),
                ("error_codigo", models.CharField(blank=True, default="", max_length=48)),
                ("error_detalle", models.CharField(blank=True, default="", max_length=200)),
                ("creado_en", models.DateTimeField(auto_now_add=True)),
                ("actualizado_en", models.DateTimeField(auto_now=True)),
                ("pyme", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,
                                           related_name="ingestas", to="pymes.pyme")),
                ("solicitado_por", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,
                                                     related_name="+", to="cuentas.usuario")),
            ],
            options={"db_table": "conocimiento_ingestademanual"},
        ),
        migrations.AddConstraint(
            model_name="ingestademanual",
            constraint=models.UniqueConstraint(fields=("pyme", "url", "estado"), name="ingesta_unica_por_url_y_estado"),
        ),
    ]
