import hashlib
import json
import os
import re
from dataclasses import dataclass
from pathlib import Path

from django.conf import settings
from django.db import transaction

from .constants import (
    DataPath,
    DataValue,
    GenerationColumn,
    GenerationKey,
    GenerationPath,
    GenerationPrompt,
    GenerationRule,
    SparkDefault,
    SparkEnv,
)
from .models import QuestionAnswer
from .utils.ds_utils import cut_word
from .utils.stopwords import STOPWORDS


@dataclass(frozen=True)
class CommentBatch:
    batch_id: str
    source: str
    title: str
    comments: str


@dataclass(frozen=True)
class QaPair:
    question: str
    answer: str


class GenerationPaths:
    def __init__(self, source=None, output=None):
        self.repo = Path(settings.BASE_DIR).parents[1]
        self.source = self._path(source or DataPath.COMMENT_SHARDS)
        self.output = self._path(output or GenerationPath.ROOT)

    def _path(self, value):
        path = Path(value)
        return path if path.is_absolute() else self.repo / path


class CommentBatcher:
    def __init__(self, root):
        self.root = root

    def batches(self):
        from openpyxl import load_workbook

        for path in sorted(self.root.glob(DataValue.COMMENT_GLOB)):
            suffix = path.stem.removeprefix("comments_")
            if not suffix.isdigit():
                continue
            book = load_workbook(path, read_only=True, data_only=True)
            try:
                yield from self._sheet(path, book.active)
            finally:
                book.close()

    def _sheet(self, path, sheet):
        title = ""
        comments = []
        size = 0
        for row in sheet.iter_rows(min_row=2, values_only=True):
            next_title = str(row[GenerationColumn.TITLE] or "").strip()
            comment = str(row[GenerationColumn.COMMENT] or "").strip()
            if not next_title or not comment:
                continue
            if comments and (next_title != title or size + len(comment) > GenerationRule.MAX_CHARS):
                yield self._batch(path, title, comments)
                comments = []
                size = 0
            title = next_title
            comments.append(comment)
            size += len(comment)
        if comments:
            yield self._batch(path, title, comments)

    @staticmethod
    def _batch(path, title, comments):
        text = "。".join(comments)
        value = f"{path.name}\0{title}\0{text}".encode("utf-8")
        return CommentBatch(
            batch_id=hashlib.sha256(value).hexdigest(),
            source=path.name,
            title=title,
            comments=text,
        )


class ResponseParser:
    question = re.compile(r"^问题[:：]\s*(.+)$", re.MULTILINE)
    answer = re.compile(r"^答案[:：]\s*(.+)$", re.MULTILINE)

    @classmethod
    def parse(cls, text):
        questions = cls.question.findall(text)
        answers = cls.answer.findall(text)
        return tuple(
            QaPair(question=question.strip(), answer=answer.strip())
            for question, answer in zip(questions, answers)
            if question.strip() and answer.strip()
        )


class SparkClient:
    def __init__(self):
        self.url = os.getenv(SparkEnv.URL, SparkDefault.URL).strip()
        self.app_id = os.getenv(SparkEnv.APP_ID, "").strip()
        self.secret = os.getenv(SparkEnv.SECRET, "").strip()
        self.key = os.getenv(SparkEnv.KEY, "").strip()
        self.domain = os.getenv(SparkEnv.DOMAIN, SparkDefault.DOMAIN).strip()
        self.client = self._create()

    def _create(self):
        from sparkai.llm.llm import ChatSparkLLM

        missing = [
            item.value
            for item, value in (
                (SparkEnv.APP_ID, self.app_id),
                (SparkEnv.SECRET, self.secret),
                (SparkEnv.KEY, self.key),
            )
            if not value
        ]
        if missing:
            raise RuntimeError(f"SparkAI 环境变量未配置: {', '.join(missing)}")
        return ChatSparkLLM(
            spark_api_url=self.url,
            spark_app_id=self.app_id,
            spark_api_key=self.key,
            spark_api_secret=self.secret,
            spark_llm_domain=self.domain,
            streaming=False,
        )

    def generate(self, batch):
        from sparkai.core.messages import ChatMessage

        prompt = GenerationPrompt.TEMPLATE.format(title=batch.title, comments=batch.comments)
        response = self.client.generate([[ChatMessage(role="user", content=prompt)]])
        return ResponseParser.parse(response.generations[0][0].text)


class PairStore:
    def __init__(self, path):
        self.path = path

    def ids(self):
        if not self.path.is_file():
            return set()
        return {
            item[GenerationKey.BATCH_ID]
            for item in self.read()
            if item.get(GenerationKey.BATCH_ID)
        }

    def append(self, batch, pairs):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as stream:
            for pair in pairs:
                payload = {
                    GenerationKey.BATCH_ID: batch.batch_id,
                    GenerationKey.SOURCE: batch.source,
                    GenerationKey.TITLE: batch.title,
                    GenerationKey.QUESTION: pair.question,
                    GenerationKey.ANSWER: pair.answer,
                }
                stream.write(json.dumps(payload, ensure_ascii=False) + "\n")

    def read(self):
        if not self.path.is_file():
            return tuple()
        rows = []
        for number, line in enumerate(self.path.read_text(encoding="utf-8").splitlines(), start=1):
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"生成结果第 {number} 行不是有效 JSON") from exc
        return tuple(rows)


class GenerationRunner:
    def __init__(self, paths=None):
        self.paths = paths or GenerationPaths()

    def run(self, dry_run=False, max_batches=None):
        self.paths.output.mkdir(parents=True, exist_ok=True)
        store = PairStore(self.paths.output / GenerationPath.PAIRS)
        completed = store.ids()
        client = None if dry_run else SparkClient()
        result = {
            GenerationKey.PLANNED: 0,
            GenerationKey.GENERATED: 0,
            GenerationKey.SKIPPED: 0,
            GenerationKey.FAILED: 0,
            GenerationKey.OUTPUT: str(store.path),
            GenerationKey.ERROR: [],
        }
        for batch in CommentBatcher(self.paths.source).batches():
            if max_batches is not None and result[GenerationKey.PLANNED] >= max_batches:
                break
            result[GenerationKey.PLANNED] += 1
            if batch.batch_id in completed:
                result[GenerationKey.SKIPPED] += 1
                continue
            if dry_run:
                continue
            try:
                pairs = client.generate(batch)
                if not pairs:
                    raise ValueError("模型响应中没有有效问答对")
                store.append(batch, pairs)
                result[GenerationKey.GENERATED] += len(pairs)
            except Exception as exc:
                result[GenerationKey.FAILED] += 1
                result[GenerationKey.ERROR].append(
                    {GenerationKey.BATCH_ID: batch.batch_id, GenerationKey.ERROR: f"{type(exc).__name__}: {exc}"}
                )
        summary = self.paths.output / GenerationPath.SUMMARY
        summary.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        return summary, result


class QaImporter:
    def run(self, source, apply=False):
        rows = PairStore(Path(source)).read()
        existing = set(
            QuestionAnswer.objects.values_list(GenerationKey.QUESTION, GenerationKey.ANSWER)
        )
        records = []
        seen = set()
        duplicates = 0
        for row in rows:
            question = str(row.get(GenerationKey.QUESTION, "")).strip()
            answer = str(row.get(GenerationKey.ANSWER, "")).strip()
            pair = (question, answer)
            if not question or not answer:
                raise ValueError("生成结果包含空问题或空答案")
            if pair in existing or pair in seen:
                duplicates += 1
                continue
            seen.add(pair)
            cuts = {
                word.strip()
                for word in cut_word(question)
                if word.strip() and word not in STOPWORDS
            }
            records.append(
                QuestionAnswer(
                    question=question,
                    answer=answer,
                    cuts=DataValue.CUT_SEPARATOR.join(sorted(cuts)),
                )
            )
        if apply:
            with transaction.atomic():
                QuestionAnswer.objects.bulk_create(records, batch_size=GenerationRule.BULK_SIZE)
        return {
            GenerationKey.IMPORTED: len(records),
            GenerationKey.DUPLICATES: duplicates,
            GenerationKey.APPLIED: apply,
        }
