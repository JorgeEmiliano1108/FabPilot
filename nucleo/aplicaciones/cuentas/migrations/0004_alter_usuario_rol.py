# Deriva previa detectada por test_migraciones_al_dia: la etiqueta de R-05 cambió en nucleo_comun.roles sin su migración.
# Solo cambia `choices`; no emite SQL.
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("cuentas", "0003_consolidar_roles")]

    operations = [
        migrations.AlterField(
            model_name="usuario",
            name="rol",
            field=models.CharField(choices=[("R-01", "Administrador de la PYME"), ("R-04", "Técnico"), ("R-05", "Vigilante de la aplicación")],
                                   max_length=4),
        ),
    ]
