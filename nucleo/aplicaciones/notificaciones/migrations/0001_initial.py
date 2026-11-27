from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("pymes", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="Notificacion",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("tipo", models.CharField(choices=[("alerta", "Alerta"), ("mantenimiento", "Mantenimiento"),
                                                   ("borrador", "Borrador")], max_length=16)),
                ("titulo", models.CharField(max_length=200)),
                ("cuerpo", models.TextField()),
                ("leida", models.BooleanField(default=False)),
                ("creado", models.DateTimeField(auto_now_add=True)),
                ("referencia_id", models.CharField(blank=True, default="", max_length=80)),
                ("pyme", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,
                                           related_name="notificaciones", to="pymes.pyme")),
            ],
            options={"db_table": "notificaciones_notificacion"},
        ),
    ]
