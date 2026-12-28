from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import connection
from psycopg import sql


class Command(BaseCommand):
    help = "Создать отдельные PostgreSQL-базы практик 3.1 и 3.2, если их ещё нет."

    def handle(self, *args, **options):
        prefix = settings.DATABASES["default"]["NAME"]
        with connection.cursor() as cursor:
            for suffix in ["practice31", "practice32"]:
                name = f"{prefix}_{suffix}"
                if len(name.encode()) > 63:
                    raise ValueError("Имя базы PostgreSQL превышает 63 байта.")
                cursor.execute("SELECT 1 FROM pg_database WHERE datname = %s", [name])
                if cursor.fetchone() is None:
                    cursor.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
                    self.stdout.write(f"Создана база {name}")
                else:
                    self.stdout.write(f"База {name} уже существует")
