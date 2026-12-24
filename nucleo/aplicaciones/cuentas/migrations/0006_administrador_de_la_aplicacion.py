"""ADR 0068: R-05 se llama Administrador de la aplicación. Solo cambia la etiqueta: el código y los permisos son los mismos."""
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("cuentas", "0005_retirar_administrador_de_pyme")]

    operations = [
        migrations.AlterField(
            model_name="usuario", name="rol",
            field=models.CharField(choices=[("R-04", "Técnico"), ("R-05", "Administrador de la aplicación")], max_length=4),
        ),
    ]
