import json

from django.core.management.base import BaseCommand

from chat.data_pipeline import IndexBuilder


class Command(BaseCommand):
    help = "Plan or atomically rebuild the QA inverted index with one-based database IDs"

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true")

    def handle(self, *args, **options):
        result = IndexBuilder().run(apply=options["apply"])
        label = "Index rebuilt" if options["apply"] else "Dry-run only"
        payload = json.dumps(result, ensure_ascii=False)
        self.stdout.write(self.style.SUCCESS(f"{label}: {payload}"))
