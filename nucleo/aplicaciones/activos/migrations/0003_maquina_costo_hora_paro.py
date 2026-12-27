import django.core.validators
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("activos", "0002_maquina_fecha_compra_maquina_marca_maquina_modelo_and_more")]

    operations = [
        migrations.AddField(
            model_name="maquina",
            name="costo_hora_paro",
            field=models.DecimalField(blank=True, decimal_places=2, max_digits=12, null=True,
                                      validators=[django.core.validators.MinValueValidator(0)]),
        ),
        migrations.AddConstraint(
            model_name="maquina",
            constraint=models.CheckConstraint(
                condition=models.Q(("costo_hora_paro__gte", 0), ("costo_hora_paro__isnull", True), _connector="OR"),
                name="maquina_costo_no_negativo"),
        ),
    ]
