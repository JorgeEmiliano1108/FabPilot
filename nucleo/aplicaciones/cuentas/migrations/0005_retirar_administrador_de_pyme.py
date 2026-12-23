"""ADR 0065: se retira el rol Administrador de la PYME (R-01). Sus cuentas pasan a Técnico (R-04), que hereda sus permisos."""
from django.db import migrations, models


def pasar_a_tecnico(apps, schema_editor):
    apps.get_model("cuentas", "Usuario").objects.filter(rol="R-01").update(rol="R-04")


class Migration(migrations.Migration):
    dependencies = [("cuentas", "0004_alter_usuario_rol")]

    operations = [
        migrations.RunPython(pasar_a_tecnico, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="usuario", name="rol",
            field=models.CharField(choices=[("R-04", "Técnico"), ("R-05", "Vigilante de la aplicación")], max_length=4),
        ),
    ]
