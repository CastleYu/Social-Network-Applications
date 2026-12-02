import hashlib
import json
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path

from django.conf import settings
from django.db import transaction

from .constants import (
    DataAsset,
    DataColumn,
    DataPath,
    DataRule,
    DataValue,
    ManifestKey,
)
from .models import EvaluationQuestionAnswer, InvertedIndex, QuestionAnswer, Spots


class ProjectPaths:
    def __init__(self):
        self.repo = Path(settings.BASE_DIR).parents[1]

    def resolve(self, path):
        return self.repo / path


class FileDigest:
    @staticmethod
    def run(path):
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()


class WorkbookManifest:
    header = tuple(item.value for item in DataColumn)

    def __init__(self, paths=None):
        self.paths = paths or ProjectPaths()

    def build(self):
        from openpyxl import load_workbook

        root = self.paths.resolve(DataPath.COMMENT_SHARDS)
        files = []
        total = 0
        for path in sorted(root.glob(DataValue.COMMENT_GLOB)):
            suffix = path.stem.removeprefix("comments_")
            if not suffix.isdigit():
                continue
            book = load_workbook(path, read_only=True, data_only=True)
            sheet = book.active
            header = tuple(next(sheet.iter_rows(min_row=1, max_row=1, values_only=True)))
            rows = max(0, sheet.max_row - 1)
            book.close()
            if header != self.header:
                raise ValueError(f"数据表头不一致: {path}")
            total += rows
            files.append(
                {
                    ManifestKey.PATH: path.relative_to(self.paths.repo).as_posix(),
                    ManifestKey.ROWS: rows,
                    ManifestKey.BYTES: path.stat().st_size,
                    ManifestKey.SHA256: FileDigest.run(path),
                    ManifestKey.HEADER: list(header),
                }
            )
        return {
            ManifestKey.FILES: files,
            ManifestKey.ROWS: total,
            ManifestKey.BYTES: sum(item[ManifestKey.BYTES] for item in files),
        }


class CrawlerManifest:
    def __init__(self, paths=None):
        self.paths = paths or ProjectPaths()

    def build(self):
        current = list(self.paths.resolve(DataPath.CRAWLER).glob(DataValue.CRAWLER_GLOB))
        backup = list(self.paths.resolve(DataPath.CRAWLER_BACKUP).glob(DataValue.CRAWLER_GLOB))
        names = {path.name for path in [*current, *backup]}
        return {
            ManifestKey.CURRENT_FILES: len(current),
            ManifestKey.BACKUP_FILES: len(backup),
            ManifestKey.UNIQUE_FILES: len(names),
            ManifestKey.BYTES: sum(path.stat().st_size for path in [*current, *backup]),
        }


class DatabaseManifest:
    @staticmethod
    def build():
        return {
            ManifestKey.QA: QuestionAnswer.objects.count(),
            ManifestKey.INDEX: InvertedIndex.objects.count(),
            ManifestKey.EVALUATION: EvaluationQuestionAnswer.objects.count(),
            ManifestKey.SPOTS: Spots.objects.count(),
        }


class DataPipeline:
    def __init__(self, paths=None):
        self.paths = paths or ProjectPaths()

    def audit(self):
        comments = WorkbookManifest(self.paths).build()
        return {
            ManifestKey.GENERATED_AT: datetime.now(UTC).isoformat(),
            ManifestKey.REQUIREMENT_MIN_ROWS: int(DataRule.MIN_ROWS),
            ManifestKey.REQUIREMENT_MET: comments[ManifestKey.ROWS] >= DataRule.MIN_ROWS,
            ManifestKey.CRAWLER: CrawlerManifest(self.paths).build(),
            ManifestKey.COMMENTS: comments,
            ManifestKey.DATABASE: DatabaseManifest.build(),
        }

    def run(self, apply_index=False):
        return {
            ManifestKey.MANIFEST: self.audit(),
            ManifestKey.INDEX: IndexBuilder().run(apply=apply_index),
        }


class DataManifestStore:
    def __init__(self, paths=None):
        self.paths = paths or ProjectPaths()

    def save(self, payload, target=None):
        path = self._path(target) if target else self.paths.resolve(DataPath.ARTIFACT_DIR) / DataPath.LATEST_MANIFEST
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return path

    def _path(self, target):
        path = Path(target)
        return path if path.is_absolute() else Path(settings.BASE_DIR) / path


class IndexBuilder:
    def plan(self):
        terms = self._terms()
        return {
            ManifestKey.SOURCE_ROWS: QuestionAnswer.objects.count(),
            ManifestKey.TERMS: len(terms),
            ManifestKey.POSTINGS: sum(len(ids) for ids in terms.values()),
            ManifestKey.APPLIED: False,
        }, terms

    def run(self, apply=False):
        result, terms = self.plan()
        if not apply:
            return result
        records = [
            InvertedIndex(
                cut=term,
                ids=DataValue.CUT_SEPARATOR.join(str(item) for item in ids),
            )
            for term, ids in sorted(terms.items())
        ]
        with transaction.atomic():
            InvertedIndex.objects.all().delete()
            InvertedIndex.objects.bulk_create(records, batch_size=500)
        result[ManifestKey.APPLIED] = True
        return result

    @staticmethod
    def _terms():
        terms = defaultdict(list)
        rows = QuestionAnswer.objects.only("id", "cuts").iterator(chunk_size=1000)
        for row in rows:
            cuts = {item.strip() for item in row.cuts.split(DataValue.CUT_SEPARATOR) if item.strip()}
            for cut in cuts:
                terms[cut].append(row.id)
        return terms
