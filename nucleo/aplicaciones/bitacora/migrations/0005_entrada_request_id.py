from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("bitacora", "0004_entrada_referencia")]

    operations = [
        migrations.AddField(
            model_name="entrada",
            name="request_id",
            # El código anterior a S-04 no conoce la columna; el valor por defecto en la base de datos
            # permite migrar antes de reiniciar y volver a la imagen anterior sin romper la bitácora.
            field=models.CharField(blank=True, db_default="", max_length=64),
        ),
    ]
