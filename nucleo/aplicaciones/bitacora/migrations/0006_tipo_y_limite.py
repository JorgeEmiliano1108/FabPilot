from django.db import migrations, models

TIPOS = [
    ("nota_tecnica", "Nota técnica"),
    ("cierre_paro", "Cierre de paro"),
    ("correccion_paro", "Corrección de paro"),
    ("decision_borrador", "Decisión de borrador"),
    ("agente", "Agente"),
    ("sistema", "Sistema"),
]


def rellenar_tipos(apps, schema_editor):
    """Clasifica lo ya escrito sin romper la inmutabilidad.

    El disparador de solo inserción (RF-11) bloquea todo UPDATE; el rol que migra es dueño de la
    tabla, así que lo desactiva solo durante el relleno. Donde además es el usuario de la aplicación
    (la demo en Render) `0003` le quitó UPDATE: se lo concede y lo retira en la misma transacción.
    """
    Entrada = apps.get_model("bitacora", "Entrada")
    with schema_editor.connection.cursor() as cursor:
        cursor.execute("SELECT has_table_privilege('bitacora_entrada', 'UPDATE')")
        sin_permiso = not cursor.fetchone()[0]
        if sin_permiso:
            cursor.execute("GRANT UPDATE ON bitacora_entrada TO CURRENT_USER")
        cursor.execute("ALTER TABLE bitacora_entrada DISABLE TRIGGER bitacora_sin_update_delete")
        Entrada.objects.filter(actor_tipo="agente").update(tipo="agente")
        Entrada.objects.filter(referencia__startswith="paro:").update(tipo="cierre_paro")
        Entrada.objects.filter(usuario__isnull=False, maquina__isnull=False, referencia="").update(tipo="nota_tecnica")
        cursor.execute("ALTER TABLE bitacora_entrada ENABLE TRIGGER bitacora_sin_update_delete")
        if sin_permiso:
            cursor.execute("REVOKE UPDATE ON bitacora_entrada FROM CURRENT_USER")


class Migration(migrations.Migration):
    dependencies = [("bitacora", "0005_entrada_maquina")]

    operations = [
        migrations.AddField(
            "entrada",
            "tipo",
            models.CharField(choices=TIPOS, default="sistema", max_length=20),
        ),
        migrations.AlterField(
            "entrada",
            "accion",
            models.CharField(max_length=500),
        ),
        migrations.RunPython(rellenar_tipos, migrations.RunPython.noop),
    ]
