from django.core.management.base import BaseCommand

from chat.data_pipeline import DataManifestStore, DataPipeline


class Command(BaseCommand):
    help = "Audit crawler assets, comment shards, and QA database counts"

    def add_arguments(self, parser):
        parser.add_argument("--output")

    def handle(self, *args, **options):
        payload = DataPipeline().audit()
        target = DataManifestStore().save(payload, target=options["output"])
        self.stdout.write(self.style.SUCCESS(f"Data manifest saved: {target}"))
