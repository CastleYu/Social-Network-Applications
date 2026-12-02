import json

from django.core.management.base import BaseCommand, CommandError

from chat.crawler import CrawlerPaths, CrawlRunner


class Command(BaseCommand):
    help = "Crawl Ctrip spot comments with spot-level resume and a persisted run summary"

    def add_arguments(self, parser):
        parser.add_argument("--source")
        parser.add_argument("--output")
        parser.add_argument("--driver-path")
        parser.add_argument("--max-pages", type=int)
        parser.add_argument("--headful", action="store_true")
        parser.add_argument("--overwrite", action="store_true")

    def handle(self, *args, **options):
        if options["max_pages"] is not None and options["max_pages"] < 1:
            raise CommandError("max-pages >= 1 is required")
        paths = CrawlerPaths(source=options["source"], output=options["output"])
        path, payload = CrawlRunner(paths).run(
            driver_path=options["driver_path"],
            headless=not options["headful"],
            overwrite=options["overwrite"],
            max_pages=options["max_pages"],
        )
        self.stdout.write(self.style.SUCCESS(json.dumps({"path": str(path), **payload}, ensure_ascii=False)))
