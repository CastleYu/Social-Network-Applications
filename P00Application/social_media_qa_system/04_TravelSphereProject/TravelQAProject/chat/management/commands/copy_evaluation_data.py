from django.core.management.base import BaseCommand
from django.db import transaction

from chat.models import QuestionAnswer, NewEvaluationQuestionAnswer


class Command(BaseCommand):
    help = 'Extract a percentage of data from QuestionAnswer to NewEvaluationQuestionAnswer'

    def add_arguments(self, parser):
        parser.add_argument('percentage', type=float, help='Percentage of data to extract')

    def handle(self, *args, **kwargs):
        percentage = kwargs['percentage']
        if not 0 < percentage < 100:
            self.stdout.write(self.style.ERROR('[COMMAND] Percentage must be between 0 and 100'))
            return

        with transaction.atomic():
            qa_count = QuestionAnswer.objects.count()
            sample_size = int(qa_count * (percentage / 100))
            qa_sample = QuestionAnswer.objects.order_by('?')[:sample_size]

            for qa in qa_sample:
                NewEvaluationQuestionAnswer.objects.create(
                    question=qa.question,
                    answer=qa.answer,
                    label=1  # Assuming all answers are correct; adjust based on actual use case
                )

            self.stdout.write(
                self.style.SUCCESS(
                    f'[COMMAND] Successfully extracted {sample_size} records to NewEvaluationQuestionAnswer'))
