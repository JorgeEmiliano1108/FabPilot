from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True

    dependencies = [("cuentas", "0003_consolidar_roles"), ("pymes", "0001_initial")]

    operations = [
        migrations.CreateModel(
            name="Feedback",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("tipo", models.CharField(choices=[("utilidad", "Utilidad del diagnóstico"),
                                                  ("repuesto", "Corrección del Repuesto")], max_length=16)),
                ("referencia_id", models.PositiveBigIntegerField()),
                ("valor", models.CharField(choices=[("util", "Útil"), ("no_util", "No útil"),
                                                    ("correcto", "Correcto"), ("incorrecto", "Incorrecto")], max_length=16)),
                ("nota", models.TextField(blank=True, default="")),
                ("creado", models.DateTimeField(auto_now_add=True)),
                ("pyme", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,
                                           related_name="feedback", to="pymes.pyme")),
                ("usuario", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,
                                              related_name="+", to="cuentas.usuario")),
            ],
            options={"db_table": "feedback_feedback"},
        ),
        migrations.AddConstraint(
            model_name="feedback",
            constraint=models.UniqueConstraint(fields=("pyme", "usuario", "tipo", "referencia_id"),
                                               name="feedback_unico_por_persona_y_contexto"),
        ),
    ]
