from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("cuentas", "0006_administrador_de_la_aplicacion")]

    operations = [
        migrations.AddField(model_name="usuario", name="version_de_sesion", field=models.PositiveIntegerField(default=0)),
    ]
