from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("alertas", "0007_diagnostico_outbox")]

    operations = [
        migrations.AddField(model_name="diagnostico", name="lease",
                            field=models.CharField(blank=True, default="", max_length=32)),
    ]
