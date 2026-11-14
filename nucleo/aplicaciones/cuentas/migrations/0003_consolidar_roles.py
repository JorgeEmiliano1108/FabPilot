"""D-33 / ADR 0021: los roles R-02 (jefe de mantenimiento) y R-03 (compras) pasan a R-01 (Administrador de la PYME).

No es reversible sin perder información: al volver atrás no se sabe quién era R-02 y quién R-03, así que la reversa no hace nada y esas cuentas
quedan como Administrador."""
from django.db import migrations, models


def consolidar(apps, schema_editor):
    Usuario = apps.get_model("cuentas", "Usuario")
    Usuario.objects.filter(rol__in=["R-02", "R-03"]).update(rol="R-01")


class Migration(migrations.Migration):
    dependencies = [("cuentas", "0002_intentodeacceso")]

    operations = [
        migrations.RunPython(consolidar, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="usuario",
            name="rol",
            field=models.CharField(choices=[("R-01", "Administrador de la PYME"), ("R-04", "Técnico"), ("R-05", "Operador de plataforma")], max_length=4),
        ),
    ]
