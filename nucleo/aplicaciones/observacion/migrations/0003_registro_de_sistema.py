from django.db import migrations, models

SQL_ADELANTE = """
CREATE FUNCTION observacion_log_sin_update() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION 'El registro de logs es de solo inserción';
END $$;
CREATE TRIGGER observacion_log_sin_update BEFORE UPDATE ON observacion_registro_sistema
  FOR EACH ROW EXECUTE FUNCTION observacion_log_sin_update();
-- La retención la ejecuta un rol de mantenimiento, no el de servicio: svc_django no borra ni edita.
DO $$ BEGIN
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'svc_django') THEN
    REVOKE UPDATE, DELETE ON observacion_registro_sistema FROM svc_django;
  END IF;
END $$;
"""

SQL_ATRAS = """
DROP TRIGGER observacion_log_sin_update ON observacion_registro_sistema;
DROP FUNCTION observacion_log_sin_update();
"""


class Migration(migrations.Migration):
    dependencies = [("observacion", "0002_eventodecomponente")]

    operations = [
        migrations.CreateModel(
            name="RegistroDeSistema",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("creado", models.DateTimeField(auto_now_add=True)),
                ("nivel", models.CharField(choices=[("info", "Info"), ("aviso", "Aviso"), ("error", "Error"),
                                                    ("critico", "Crítico")], default="info", max_length=10)),
                ("componente", models.CharField(max_length=40)),
                ("evento", models.CharField(blank=True, max_length=64)),
                ("mensaje", models.CharField(max_length=500)),
                ("solicitud", models.CharField(blank=True, max_length=64)),
                ("traza_id", models.CharField(blank=True, max_length=64)),
            ],
            options={
                "db_table": "observacion_registro_sistema",
                "ordering": ["-creado"],
                "indexes": [
                    models.Index(fields=["-creado"], name="obs_log_creado_idx"),
                    models.Index(fields=["componente", "-creado"], name="obs_log_comp_creado_idx"),
                    models.Index(fields=["solicitud"], name="obs_log_solicitud_idx"),
                ],
            },
        ),
        migrations.RunSQL(SQL_ADELANTE, SQL_ATRAS),
    ]
