from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [("pymes", "0001_initial")]

    operations = [
        migrations.AddField(model_name="pyme", name="aislada_desde", field=models.DateTimeField(blank=True, null=True)),
    ]
