from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("cuentas", "0001_initial")]

    operations = [
        migrations.CreateModel(
            name="IntentoDeAcceso",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("clave", models.CharField(max_length=64, unique=True)),
                ("fallidos", models.PositiveSmallIntegerField(default=0)),
                ("ultimo_fallo", models.DateTimeField(null=True)),
                ("bloqueado_hasta", models.DateTimeField(null=True)),
            ],
            options={"db_table": "cuentas_intento_acceso"},
        ),
    ]
