import json

from django.core.management.base import BaseCommand

from chat.constants import EvaluationDefault
from chat.multimodal import MultimodalEvaluator, MultimodalStore


class Command(BaseCommand):
    help = "Evaluate the shared QA boundary for text, speech transcripts and OCR text"

    def add_arguments(self, parser):
        parser.add_argument("--size", type=int, default=EvaluationDefault.SIZE)
        parser.add_argument("--output")

    def handle(self, *args, **options):
        payload = MultimodalEvaluator().run(size=options["size"])
        path = MultimodalStore().save(payload, options["output"])
        self.stdout.write(self.style.SUCCESS(json.dumps({"path": str(path), **payload}, ensure_ascii=False)))
