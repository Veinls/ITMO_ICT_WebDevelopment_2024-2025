import json

from django.core.management.base import BaseCommand
from django.core.serializers.json import DjangoJSONEncoder

from registry.exercises import create_data, run_queries


class Command(BaseCommand):
    help = "Создать 7 владельцев и 6 машин, выполнить все запросы практики 3.1."

    def add_arguments(self, parser):
        parser.add_argument(
            "--section", choices=["all", "data", "filters", "aggregates"], default="all"
        )

    def handle(self, *args, **options):
        create_data()
        result = run_queries()
        if options["section"] == "data":
            result = {
                key: value for key, value in result.items() if key not in ["filters", "aggregates"]
            }
        elif options["section"] != "all":
            result = result[options["section"]]
        self.stdout.write(json.dumps(result, cls=DjangoJSONEncoder, ensure_ascii=False, indent=2))
