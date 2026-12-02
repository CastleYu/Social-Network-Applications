from django.core.management.base import BaseCommand, CommandError

from chat.errors import ApiError
from chat.training import FineTuneService


class Command(BaseCommand):
    help = "Fine-tune the local sentence model with travel question-answer pairs"

    def add_arguments(self, parser):
        parser.add_argument("--size", type=int, default=1000)
        parser.add_argument("--epochs", type=int, default=1)
        parser.add_argument("--batch", type=int, default=8)

    def handle(self, *args, **options):
        if options["size"] < 2 or options["epochs"] < 1 or options["batch"] < 2:
            raise CommandError("size >= 2, epochs >= 1 and batch >= 2 are required")
        try:
            target, meta = FineTuneService().run(
                size=options["size"],
                epochs=options["epochs"],
                batch=options["batch"],
            )
        except (ApiError, ValueError) as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(self.style.SUCCESS(f"Fine-tuned model ready: {target}"))
        self.stdout.write(str(meta))
