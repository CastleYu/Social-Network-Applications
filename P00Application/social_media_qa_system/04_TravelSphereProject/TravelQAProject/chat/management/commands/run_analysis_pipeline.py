import json

from django.core.management.base import BaseCommand

from chat.analysis_pipeline import AnalysisPipeline
from chat.constants import AnalysisKey, AnalysisOption, AnalysisRule


class Command(BaseCommand):
    help = "Build the reproducible knowledge graph, QA clusters and word clouds"

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=AnalysisRule.LIMIT)
        parser.add_argument("--clusters", type=int, default=AnalysisRule.CLUSTERS)
        parser.add_argument("--output")
        parser.add_argument("--neo4j", action="store_true")
        parser.add_argument("--clear-neo4j", action="store_true")

    def handle(self, *args, **options):
        path, payload = AnalysisPipeline(options[AnalysisOption.OUTPUT]).run(
            limit=options[AnalysisOption.LIMIT],
            clusters=options[AnalysisOption.CLUSTERS],
            neo4j=options[AnalysisOption.NEO4J],
            clear=options[AnalysisOption.CLEAR_NEO4J],
        )
        result = {AnalysisKey.PATH: str(path), **payload}
        self.stdout.write(self.style.SUCCESS(json.dumps(result, ensure_ascii=False)))
