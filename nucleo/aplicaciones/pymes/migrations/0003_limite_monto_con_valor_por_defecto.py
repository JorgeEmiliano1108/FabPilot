from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("pymes", "0002_pyme_aislada_desde")]

    operations = [
        migrations.AlterField(
            model_name="pyme",
            name="limite_monto",
            field=models.DecimalField(decimal_places=2, default=0, max_digits=12),
        ),
    ]
