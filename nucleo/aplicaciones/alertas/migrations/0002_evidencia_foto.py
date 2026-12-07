"""La Evidencia se guarda como foto del momento: resumen y fecha ya enmascarados por C-04."""
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [("alertas", "0001_initial")]

    operations = [
        migrations.AddField(
            model_name="evidencia",
            name="resumen",
            field=models.CharField(blank=True, max_length=300),
        ),
        migrations.AddField(
            model_name="evidencia",
            name="fecha",
            field=models.CharField(blank=True, max_length=32),
        ),
    ]
