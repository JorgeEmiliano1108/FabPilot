from django.db import migrations, models
from django.utils import timezone


class Migration(migrations.Migration):
    dependencies = [("alertas", "0006_diagnostico_duracion_ms")]

    operations = [
        migrations.AddField(model_name="diagnostico", name="intentos",
                            field=models.PositiveIntegerField(default=0)),
        migrations.AddField(model_name="diagnostico", name="disponible_en",
                            field=models.DateTimeField(default=timezone.now)),
        migrations.AddField(model_name="diagnostico", name="bloqueado_hasta",
                            field=models.DateTimeField(blank=True, null=True)),
    ]
