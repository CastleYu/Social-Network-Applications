import json

from django.core.management.base import BaseCommand, CommandError

from chat.generation import GenerationPaths, GenerationRunner
from chat.constants import GenerationKey, GenerationOption


class Command(BaseCommand):
    help = "Generate resumable QA pairs from audited comment shards through SparkAI"

    def add_arguments(self, parser):
        parser.add_argument("--source")
        parser.add_argument("--output")
        parser.add_argument("--max-batches", type=int)
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, **options):
        if options[GenerationOption.MAX_BATCHES] is not None and options[GenerationOption.MAX_BATCHES] < 1:
            raise CommandError("max-batches >= 1 is required")
        paths = GenerationPaths(
            source=options[GenerationOption.SOURCE],
            output=options[GenerationOption.OUTPUT],
        )
        path, payload = GenerationRunner(paths).run(
            dry_run=options[GenerationOption.DRY_RUN],
            max_batches=options[GenerationOption.MAX_BATCHES],
        )
        self.stdout.write(
            self.style.SUCCESS(json.dumps({GenerationKey.PATH: str(path), **payload}, ensure_ascii=False))
        )
