import json

from django.core.management.base import BaseCommand

from chat.constants import ManifestKey
from chat.data_pipeline import DataManifestStore, DataPipeline


class Command(BaseCommand):
    help = "Audit immutable data assets and plan or apply the derived QA index rebuild"

    def add_arguments(self, parser):
        parser.add_argument("--apply-index", action="store_true")
        parser.add_argument("--output")

    def handle(self, *args, **options):
        payload = DataPipeline().run(apply_index=options["apply_index"])
        target = DataManifestStore().save(payload[ManifestKey.MANIFEST], target=options["output"])
        summary = {
            ManifestKey.PATH: str(target),
            ManifestKey.ROWS: payload[ManifestKey.MANIFEST][ManifestKey.COMMENTS][ManifestKey.ROWS],
            ManifestKey.REQUIREMENT_MET: payload[ManifestKey.MANIFEST][ManifestKey.REQUIREMENT_MET],
            ManifestKey.INDEX: payload[ManifestKey.INDEX],
        }
        self.stdout.write(self.style.SUCCESS(json.dumps(summary, ensure_ascii=False)))
