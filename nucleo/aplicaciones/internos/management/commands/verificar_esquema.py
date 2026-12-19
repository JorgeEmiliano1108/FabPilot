"""DT-113: compara el esquema real de la base con el de los modelos y falla si divergen.

`makemigrations --check` compara modelos y migraciones, pero no ve una base que se creó con otras migraciones. Las dos
divergencias que rompen una escritura son: una columna que el modelo espera y no existe, y una columna NOT NULL sin valor por
defecto que ningún modelo conoce (el INSERT del ORM nunca la llena). Solo lee `information_schema`: corre con `svc_django`.
"""
from django.apps import apps
from django.core.management.base import BaseCommand, CommandError
from django.db import connection


class Command(BaseCommand):
    help = "Falla si la base real no coincide con los modelos (columnas que faltan o NOT NULL ajenas)."

    def handle(self, *args, **opciones):
        problemas: list[str] = []
        with connection.cursor() as cur:
            for modelo in apps.get_models():
                if not modelo._meta.managed or modelo._meta.proxy:
                    continue
                tabla = modelo._meta.db_table
                cur.execute(
                    "select column_name, is_nullable, column_default is not null from information_schema.columns "
                    "where table_schema = current_schema() and table_name = %s", [tabla])
                reales = {c: (nulo == "YES", tiene_default) for c, nulo, tiene_default in cur.fetchall()}
                if not reales:
                    problemas.append(f"{tabla}: la tabla no existe")
                    continue
                esperadas = {f.column for f in modelo._meta.concrete_fields}
                problemas += [f"{tabla}.{c}: falta la columna que el modelo espera" for c in sorted(esperadas - reales.keys())]
                problemas += [f"{tabla}.{c}: columna NOT NULL sin valor por defecto que ningún modelo conoce"
                              for c, (nulo, tiene_default) in sorted(reales.items())
                              if c not in esperadas and not nulo and not tiene_default]
        if problemas:
            raise CommandError("el esquema real diverge de los modelos:\n  " + "\n  ".join(problemas))
        self.stdout.write("esquema: todo en orden")
