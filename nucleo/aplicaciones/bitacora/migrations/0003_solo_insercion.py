from django.db import migrations

SQL_ADELANTE = """
CREATE FUNCTION bitacora_solo_insercion() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION 'La bitácora es de solo inserción (RF-11)';
END $$;
CREATE TRIGGER bitacora_sin_update_delete BEFORE UPDATE OR DELETE ON bitacora_entrada
  FOR EACH ROW EXECUTE FUNCTION bitacora_solo_insercion();
CREATE TRIGGER bitacora_sin_truncate BEFORE TRUNCATE ON bitacora_entrada
  FOR EACH STATEMENT EXECUTE FUNCTION bitacora_solo_insercion();
-- Defensa en profundidad: además del disparador, el usuario del servicio pierde UPDATE/DELETE/TRUNCATE.
-- Condicional: el rol existe en el despliegue (infra/postgres/init-servicio.sh) pero no en las pruebas.
DO $$ BEGIN
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'svc_django') THEN
    REVOKE UPDATE, DELETE, TRUNCATE ON bitacora_entrada FROM svc_django;
  END IF;
END $$;
"""
SQL_ATRAS = """
DROP TRIGGER bitacora_sin_truncate ON bitacora_entrada;
DROP TRIGGER bitacora_sin_update_delete ON bitacora_entrada;
DROP FUNCTION bitacora_solo_insercion();
"""


class Migration(migrations.Migration):
    dependencies = [("bitacora", "0002_initial")]
    operations = [migrations.RunSQL(SQL_ADELANTE, SQL_ATRAS)]
