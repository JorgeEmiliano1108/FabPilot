from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("cuentas", "0007_usuario_version_de_sesion")]

    operations = [
        migrations.AddField(model_name="usuario", name="debe_cambiar_clave", field=models.BooleanField(db_default=False, default=False)),
    ]
