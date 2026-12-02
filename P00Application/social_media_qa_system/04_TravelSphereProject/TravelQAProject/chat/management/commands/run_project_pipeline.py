import json

from django.core.management.base import BaseCommand, CommandError

from chat.constants import AnalysisRule, EvaluationDefault, ManifestKey, ProjectKey, ProjectOption
from chat.project_pipeline import ProjectPipeline


class Command(BaseCommand):
    help = "Run the data, analysis, model and multimodal closure pipeline"

    def add_arguments(self, parser):
        parser.add_argument("--size", type=int, default=EvaluationDefault.SIZE)
        parser.add_argument("--limit", type=int, default=AnalysisRule.LIMIT)
        parser.add_argument("--clusters", type=int, default=AnalysisRule.CLUSTERS)
        parser.add_argument("--output")
        parser.add_argument("--apply-index", action="store_true")
        parser.add_argument("--quick", action="store_true")

    def handle(self, *args, **options):
        if (
            options[ProjectOption.SIZE] < 1
            or options[ProjectOption.LIMIT] < 2
            or options[ProjectOption.CLUSTERS] < 2
        ):
            raise CommandError("size >= 1, limit >= 2 and clusters >= 2 are required")
        payload = ProjectPipeline(options[ProjectOption.OUTPUT]).run(
            size=options[ProjectOption.SIZE],
            limit=options[ProjectOption.LIMIT],
            clusters=options[ProjectOption.CLUSTERS],
            apply_index=options[ProjectOption.APPLY_INDEX],
            quick=options[ProjectOption.QUICK],
        )
        data = payload[ProjectKey.DATA]
        manifest = data[ManifestKey.MANIFEST]
        summary = {
            ProjectKey.OUTPUT_ROOT: payload[ProjectKey.OUTPUT_ROOT],
            ProjectKey.QUICK: payload[ProjectKey.QUICK],
            ManifestKey.ROWS: manifest[ManifestKey.COMMENTS][ManifestKey.ROWS],
            ManifestKey.REQUIREMENT_MET: manifest[ManifestKey.REQUIREMENT_MET],
            ManifestKey.INDEX: data[ManifestKey.INDEX],
            ProjectKey.ANALYSIS: payload[ProjectKey.ANALYSIS],
        }
        self.stdout.write(self.style.SUCCESS(json.dumps(summary, ensure_ascii=False)))
