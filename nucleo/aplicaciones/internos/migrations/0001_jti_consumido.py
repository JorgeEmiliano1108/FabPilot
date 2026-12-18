# DT-97: caché de replay de los tokens de servicio en PostgreSQL, compartida por los workers.
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="JtiConsumido",
            fields=[
                ("jti", models.CharField(max_length=64, primary_key=True, serialize=False)),
                ("caduca", models.DateTimeField(db_index=True)),
            ],
            options={"db_table": "internos_jti_consumido"},
        ),
    ]
