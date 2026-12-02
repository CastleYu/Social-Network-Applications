from django.core.management.base import BaseCommand, CommandError

from chat.errors import ApiError
from chat.model_store import ModelPreparer


class Command(BaseCommand):
    help = "Download and save the public base sentence model into the local model cache"

    def add_arguments(self, parser):
        parser.add_argument("--force", action="store_true")

    def handle(self, *args, **options):
        try:
            target = ModelPreparer().run(force=options["force"])
        except ApiError as exc:
            raise CommandError(exc.message) from exc
        self.stdout.write(self.style.SUCCESS(f"Base model ready: {target}"))
