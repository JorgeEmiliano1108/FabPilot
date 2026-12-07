from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("conocimiento", "0001_ingestademanual")]

    operations = [
        migrations.AddField(
            model_name="ingestademanual",
            name="tareas",
            field=models.JSONField(blank=True, default=list),
        ),
    ]
