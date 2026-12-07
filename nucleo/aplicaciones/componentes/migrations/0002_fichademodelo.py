import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("componentes", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="FichaDeModelo",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("fuente", models.CharField(blank=True, max_length=200)),
                ("url_oficial", models.URLField(blank=True, max_length=500)),
                ("fecha_verificacion", models.DateField(blank=True, null=True)),
                ("aprobado", models.BooleanField(default=False)),
                ("aprobado_en", models.DateTimeField(blank=True, null=True)),
                ("nombre", models.CharField(blank=True, max_length=150)),
                ("marca", models.CharField(max_length=80)),
                ("modelo", models.CharField(max_length=80)),
                ("uso_previsto", models.TextField(blank=True)),
                ("mantenimiento", models.JSONField(blank=True, default=list)),
                ("markdown", models.TextField(blank=True, editable=False)),
                ("vigencia_hasta", models.DateField(blank=True, null=True)),
                ("activo", models.BooleanField(default=True)),
                ("aprobado_por", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="+", to=settings.AUTH_USER_MODEL)),
                ("pyme", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="fichas_modelo", to="pymes.pyme")),
            ],
            options={
                "db_table": "componentes_fichademodelo",
                "constraints": [
                    models.UniqueConstraint(fields=("pyme", "marca", "modelo"), name="ficha_modelo_unica_por_pyme"),
                ],
            },
        ),
    ]
