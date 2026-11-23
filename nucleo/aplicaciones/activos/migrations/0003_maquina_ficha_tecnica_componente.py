# S9 (RF-07): ficha técnica de la Máquina y componentes con vida útil.
import django.core.validators
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('activos', '0002_maquina_puntaje_riesgo_maquina_maquina_puntaje_0_1'),
        ('pymes', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='maquina',
            name='tipo',
            field=models.CharField(blank=True, max_length=80),
        ),
        migrations.AddField(
            model_name='maquina',
            name='fabricante',
            field=models.CharField(blank=True, max_length=120),
        ),
        migrations.AddField(
            model_name='maquina',
            name='modelo',
            field=models.CharField(blank=True, max_length=120),
        ),
        migrations.AddField(
            model_name='maquina',
            name='numero_serie',
            field=models.CharField(blank=True, max_length=120),
        ),
        migrations.AddField(
            model_name='maquina',
            name='fecha_puesta_en_marcha',
            field=models.DateField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='maquina',
            name='horas_de_operacion',
            field=models.DecimalField(blank=True, decimal_places=2, max_digits=12, null=True,
                                      validators=[django.core.validators.MinValueValidator(0)]),
        ),
        migrations.CreateModel(
            name='Componente',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nombre', models.CharField(max_length=150)),
                ('marca', models.CharField(blank=True, max_length=80)),
                ('modelo', models.CharField(blank=True, max_length=80)),
                ('fecha_instalacion', models.DateField(blank=True, null=True)),
                ('horas_al_instalar', models.DecimalField(blank=True, decimal_places=2, max_digits=12, null=True,
                                                          validators=[django.core.validators.MinValueValidator(0)])),
                ('vida_util_horas', models.DecimalField(blank=True, decimal_places=2, max_digits=12, null=True,
                                                        validators=[django.core.validators.MinValueValidator(0.01)])),
                ('intervalo_mantenimiento_horas',
                 models.DecimalField(blank=True, decimal_places=2, max_digits=12, null=True,
                                     validators=[django.core.validators.MinValueValidator(0.01)])),
                ('maquina', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='componentes',
                                              to='activos.maquina')),
                ('pyme', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='componentes',
                                           to='pymes.pyme')),
            ],
            options={
                'db_table': 'activos_componente',
                'ordering': ['id'],
                'constraints': [
                    models.CheckConstraint(condition=models.Q(('horas_al_instalar__gte', 0)),
                                           name='componente_horas_instalar_0'),
                    models.CheckConstraint(condition=models.Q(('vida_util_horas__gt', 0)),
                                           name='componente_vida_util_positiva'),
                    models.CheckConstraint(condition=models.Q(('intervalo_mantenimiento_horas__gt', 0)),
                                           name='componente_intervalo_positivo'),
                    models.UniqueConstraint(fields=('maquina', 'nombre'), name='componente_nombre_unico_por_maquina'),
                ],
            },
        ),
    ]
