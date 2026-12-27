from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("pymes", "0003_limite_monto_con_valor_por_defecto")]

    operations = [
        migrations.AddField(model_name="pyme", name="limite_maquinas", field=models.PositiveIntegerField(db_default=5, default=5)),
        migrations.AddField(model_name="pyme", name="licencia_vence", field=models.DateField(blank=True, null=True)),
    ]
