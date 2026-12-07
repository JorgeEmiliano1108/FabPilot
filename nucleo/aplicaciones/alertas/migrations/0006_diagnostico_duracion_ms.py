from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("alertas", "0005_evidencia_fuente_evidencia_pagina")]

    operations = [
        migrations.AddField(
            model_name="diagnostico",
            name="duracion_ms",
            field=models.PositiveIntegerField(default=0),
        ),
    ]
