import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from chat.generation import QaImporter
from chat.constants import GenerationOption


class Command(BaseCommand):
    help = "Validate or transactionally import generated QA JSONL into the application database"

    def add_arguments(self, parser):
        parser.add_argument("source")
        parser.add_argument("--apply", action="store_true")

    def handle(self, *args, **options):
        source = Path(options[GenerationOption.SOURCE])
        if not source.is_file():
            raise CommandError(f"source not found: {source}")
        payload = QaImporter().run(source, apply=options[GenerationOption.APPLY])
        self.stdout.write(self.style.SUCCESS(json.dumps(payload, ensure_ascii=False)))
