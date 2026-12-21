from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("paros", "0001_initial")]

    operations = [
        migrations.AddField(model_name="paro", name="requiere_revision", field=models.BooleanField(default=False)),
    ]
