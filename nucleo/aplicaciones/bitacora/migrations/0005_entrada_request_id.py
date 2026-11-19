from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("bitacora", "0004_entrada_referencia")]

    operations = [
        migrations.AddField(
            model_name="entrada",
            name="request_id",
            field=models.CharField(blank=True, max_length=64),
        ),
    ]
