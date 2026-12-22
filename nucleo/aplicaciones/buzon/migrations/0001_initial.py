import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("pymes", "0002_pyme_aislada_desde"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Recomendacion",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("rol", models.CharField(max_length=4)),
                ("texto", models.CharField(max_length=1000)),
                ("creado", models.DateTimeField(auto_now_add=True)),
                ("pyme", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="recomendaciones", to="pymes.pyme")),
                ("usuario", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="+", to=settings.AUTH_USER_MODEL)),
            ],
            options={"db_table": "buzon_recomendacion", "ordering": ["-creado", "-pk"]},
        ),
    ]
