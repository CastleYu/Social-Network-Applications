from django.core.management.base import BaseCommand, CommandError

from chat.constants import EvaluationDefault, ModelType
from chat.evaluation import EvaluationStore, QaEvaluator


class Command(BaseCommand):
    help = "Evaluate QA retrievers with deterministic positive-pair ranking metrics"

    def add_arguments(self, parser):
        parser.add_argument("--size", type=int, default=EvaluationDefault.SIZE)
        parser.add_argument("--models", nargs="+", choices=[item.value for item in ModelType])
        parser.add_argument("--output")

    def handle(self, *args, **options):
        if options["size"] < 1:
            raise CommandError("size >= 1 is required")
        models = [ModelType(item) for item in options["models"]] if options["models"] else None
        payload = QaEvaluator().run(models=models, size=options["size"])
        target = EvaluationStore().save(payload, target=options["output"])
        self.stdout.write(self.style.SUCCESS(f"Evaluation saved: {target}"))
