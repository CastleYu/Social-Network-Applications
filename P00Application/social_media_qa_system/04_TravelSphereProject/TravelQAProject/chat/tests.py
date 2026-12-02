import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.test import Client, SimpleTestCase, TestCase
from django.urls import reverse

from .constants import (
    ApiKey,
    ApiState,
    ErrorCode,
    InputType,
    ImageValue,
    ModelEnv,
    ModelKind,
    ModelType,
    ManifestKey,
    AnalysisKey,
    MultimodalKey,
    CrawlerKey,
    GenerationKey,
    OcrEnv,
    RouteName,
    StaticPath,
)
from .analysis_pipeline import AspectMatcher, GraphBuilder, SpotMatcher
from .contracts import ImagePayload
from .crawler import CrawlerPaths, CrawlRunner, CtripParser, FileName
from .generation import QaImporter, ResponseParser
from .model_store import SentenceModelStore
from .models import InvertedIndex, QuestionAnswer, Spots
from .repositories import QuestionRepository
from .services import QueryService
from .views import QueryView
from .errors import DependencyUnavailable
from .evaluation import QaEvaluator
from .multimodal import MultimodalEvaluator
from .data_pipeline import IndexBuilder
from .utils.image_process import OcrClient, OcrError


class StubOcr:
    def __init__(self, text):
        self.text = text

    def read(self, image):
        return self.text


class HealthViewTests(TestCase):
    def test_health_reports_database_and_dataset(self):
        response = self.client.get(reverse(RouteName.HEALTH))

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload[ApiKey.STATUS], ApiState.OK)
        self.assertEqual(payload[ApiKey.DATABASE], ApiState.OK)
        self.assertEqual(payload[ApiKey.QA_COUNT], 0)


class CrawlerContractTests(SimpleTestCase):
    def test_comment_fields_and_dynamic_page_count_are_parsed(self):
        row = CtripParser.row(
            "发表于 2024-08-10",
            "IP属地：上海",
            "评分 4.5分",
            "景色很好",
            "12",
        )

        self.assertEqual(row, ("2024-08-10", "上海", "4.5", "景色很好", "12"))
        self.assertEqual(CtripParser.pages("1 2 3 42 下一页"), 42)

    def test_windows_invalid_filename_characters_are_replaced(self):
        self.assertEqual(FileName.clean('景点:A/B?'), "景点_A_B_")

    def test_existing_spot_is_resumed_without_starting_browser(self):
        with TemporaryDirectory() as root:
            base = Path(root)
            source = base / "spots.txt"
            output = base / "output"
            output.mkdir()
            source.write_text("https://example.com/spot 西湖\n", encoding="utf-8")
            (output / "result_西湖.xls").touch()

            with patch("chat.crawler.ChromeFactory.create") as factory:
                _, payload = CrawlRunner(CrawlerPaths(source, output)).run()

            factory.assert_not_called()
            self.assertEqual(payload[CrawlerKey.SKIPPED], 1)
            self.assertEqual(payload[CrawlerKey.FAILED], 0)


class GenerationContractTests(TestCase):
    def test_model_response_is_parsed_into_aligned_pairs(self):
        pairs = ResponseParser.parse("问题：门票贵吗？\n答案：免费。\n问题：适合亲子吗？\n答案：适合。")

        self.assertEqual(len(pairs), 2)
        self.assertEqual(pairs[0].question, "门票贵吗？")
        self.assertEqual(pairs[0].answer, "免费。")

    def test_import_is_deduplicated_and_requires_explicit_apply(self):
        with TemporaryDirectory() as root:
            source = Path(root) / "pairs.jsonl"
            row = {
                GenerationKey.QUESTION: "西湖门票贵吗？",
                GenerationKey.ANSWER: "西湖免费开放。",
            }
            source.write_text(
                json.dumps(row, ensure_ascii=False) + "\n" + json.dumps(row, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )

            plan = QaImporter().run(source)
            applied = QaImporter().run(source, apply=True)

        self.assertFalse(plan[GenerationKey.APPLIED])
        self.assertEqual(plan[GenerationKey.IMPORTED], 1)
        self.assertEqual(applied[GenerationKey.IMPORTED], 1)
        self.assertEqual(applied[GenerationKey.DUPLICATES], 1)
        self.assertEqual(QuestionAnswer.objects.count(), 1)


class QuestionRepositoryTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        for number in range(4):
            QuestionAnswer.objects.create(
                question=f"西湖景点问题{number}",
                answer=f"西湖答案{number}",
                cuts="西湖,景点",
            )
        InvertedIndex.objects.create(cut="西湖", ids="0,1,2,3")

    def test_legacy_zero_based_index_maps_to_django_ids(self):
        records = QuestionRepository().candidates("西湖", 10)

        self.assertEqual([record.id for record in records], [1, 2, 3, 4])


class IndexBuilderTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        QuestionAnswer.objects.create(question="西湖怎么玩", answer="建议步行", cuts="西湖,旅游")
        QuestionAnswer.objects.create(question="故宫怎么玩", answer="建议预约", cuts="故宫,旅游")

    def test_dry_run_does_not_replace_index(self):
        InvertedIndex.objects.create(cut="旧索引", ids="0")

        result = IndexBuilder().run()

        self.assertFalse(result[ManifestKey.APPLIED])
        self.assertTrue(InvertedIndex.objects.filter(cut="旧索引").exists())

    def test_apply_is_idempotent_and_uses_database_ids(self):
        first = IndexBuilder().run(apply=True)
        second = IndexBuilder().run(apply=True)

        self.assertTrue(first[ManifestKey.APPLIED])
        self.assertTrue(second[ManifestKey.APPLIED])
        self.assertEqual(InvertedIndex.objects.count(), 3)
        self.assertEqual(InvertedIndex.objects.get(cut="旅游").ids, "1,2")


class AnalysisPipelineTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        Spots.objects.create(spot_name="西湖")
        Spots.objects.create(spot_name="title")
        QuestionAnswer.objects.create(
            question="西湖门票贵吗",
            answer="西湖不收费，服务也很好",
            cuts="西湖,门票,服务",
        )

    def test_matchers_filter_dirty_spots_and_extract_aspects(self):
        spots = SpotMatcher()

        self.assertEqual(spots.match("西湖服务如何"), ("西湖",))
        self.assertEqual(spots.match("title 服务"), ())
        self.assertEqual(len(AspectMatcher.match("门票价格与服务态度")), 2)

    def test_graph_contains_weighted_domain_relations(self):
        graph = GraphBuilder().build(limit=10)

        self.assertEqual(graph[AnalysisKey.RECORD_COUNT], 1)
        self.assertEqual(len(graph[AnalysisKey.EDGES]), 2)
        self.assertTrue(all(edge[AnalysisKey.WEIGHT] == 1 for edge in graph[AnalysisKey.EDGES]))


class QueryApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        for number in range(4):
            QuestionAnswer.objects.create(
                question=f"西湖有哪些景点{number}",
                answer=f"推荐景点{number}",
                cuts="西湖,景点",
            )
        InvertedIndex.objects.create(cut="西湖", ids="0,1,2,3")

    def test_retrieval_returns_three_unique_answers(self):
        response = self.client.post(
            reverse(RouteName.RESPONSE),
            data=json.dumps(self._payload()),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload[ApiKey.STATUS], 200)
        self.assertEqual(len(payload[ApiKey.RESPONSE]), 3)
        self.assertEqual(len(set(payload[ApiKey.RESPONSE])), 3)

    def test_invalid_json_returns_contract_error(self):
        response = self.client.post(
            reverse(RouteName.RESPONSE),
            data="not-json",
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()[ApiKey.CODE], ErrorCode.INVALID_JSON)

    def test_unknown_model_is_rejected(self):
        payload = self._payload()
        payload[ApiKey.MODEL] = "missing_model"

        response = self.client.post(
            reverse(RouteName.RESPONSE),
            data=json.dumps(payload),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()[ApiKey.CODE], ErrorCode.INVALID_MODEL)

    def test_non_string_model_is_rejected(self):
        payload = self._payload()
        payload[ApiKey.MODEL] = {"unexpected": "object"}

        response = self.client.post(
            reverse(RouteName.RESPONSE),
            data=json.dumps(payload),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()[ApiKey.CODE], ErrorCode.INVALID_MODEL)

    def test_invalid_image_is_rejected_before_external_ocr(self):
        payload = self._payload()
        payload[ApiKey.INPUT_TYPE] = InputType.IMAGE
        payload[ApiKey.DATA] = "data:text/plain;base64,bm90LWltYWdl"

        response = self.client.post(
            reverse(RouteName.RESPONSE),
            data=json.dumps(payload),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()[ApiKey.CODE], ErrorCode.INVALID_IMAGE)

    def test_speech_transcript_uses_shared_query_api(self):
        payload = self._payload()
        payload[ApiKey.INPUT_TYPE] = InputType.SPEECH

        response = self.client.post(
            reverse(RouteName.RESPONSE),
            data=json.dumps(payload),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()[ApiKey.RESPONSE]), 3)

    def test_image_ocr_text_uses_shared_query_api(self):
        payload = self._payload()
        payload[ApiKey.INPUT_TYPE] = InputType.IMAGE
        payload[ApiKey.DATA] = ImageValue.FIXTURE
        service = QueryService(ocr=StubOcr("西湖有哪些景点"))

        with patch.object(QueryView, "service", service):
            response = self.client.post(
                reverse(RouteName.RESPONSE),
                data=json.dumps(payload),
                content_type="application/json",
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()[ApiKey.RESPONSE]), 3)

    def test_untrained_model_returns_service_unavailable(self):
        payload = self._payload()
        payload[ApiKey.MODEL] = ModelType.FINE_TUNING

        with patch.dict(os.environ, {ModelEnv.FINE_TUNED_PATH: "model_cache/missing-test"}):
            response = self.client.post(
                reverse(RouteName.RESPONSE),
                data=json.dumps(payload),
                content_type="application/json",
            )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()[ApiKey.CODE], ErrorCode.MODEL_UNAVAILABLE)

    def test_csrf_is_required_and_valid_token_is_accepted(self):
        client = Client(enforce_csrf_checks=True)
        denied = client.post(
            reverse(RouteName.RESPONSE),
            data=json.dumps(self._payload()),
            content_type="application/json",
        )
        self.assertEqual(denied.status_code, 403)

        page = client.get(reverse(RouteName.CHAT))
        token = page.cookies["csrftoken"].value
        accepted = client.post(
            reverse(RouteName.RESPONSE),
            data=json.dumps(self._payload()),
            content_type="application/json",
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(accepted.status_code, 200)

    @staticmethod
    def _payload():
        return {
            ApiKey.INPUT_TYPE: InputType.TEXT,
            ApiKey.MODEL: ModelType.RETRIEVAL,
            ApiKey.DATA: "西湖有哪些景点",
        }


class OcrClientTests(SimpleTestCase):
    def test_missing_credentials_fail_before_request(self):
        env = {
            OcrEnv.TOKEN: "",
            OcrEnv.LICENSE: "",
        }
        with patch.dict(os.environ, env, clear=False):
            with self.assertRaisesRegex(OcrError, "not configured"):
                OcrClient().read("image-data")

    def test_data_url_is_normalized_to_raw_base64(self):
        data = ImagePayload.parse(ImageValue.FIXTURE)

        self.assertNotIn("data:", data)
        self.assertGreater(len(data), 20)


class ModelStoreTests(SimpleTestCase):
    def test_incomplete_model_directory_is_not_ready(self):
        store = SentenceModelStore(root="model_cache/test-root")
        with patch.dict(os.environ, {ModelEnv.BASE_PATH: "model_cache/missing-test"}):
            self.assertFalse(store.ready(ModelKind.BASE))

    def test_unknown_model_path_fails_without_downloading(self):
        store = SentenceModelStore(root="model_cache/test-root")
        with patch.dict(os.environ, {ModelEnv.BASE_PATH: "model_cache/missing-test"}):
            with self.assertRaisesRegex(DependencyUnavailable, "尚未准备"):
                store.load(ModelKind.BASE)


class StubRecord:
    def __init__(self, question, answer):
        self.question = question
        self.answer = answer


class StubSelector:
    def take(self, size):
        return [StubRecord("问题一", "答案一"), StubRecord("问题二", "答案二")][:size]


class StubRetriever:
    def search(self, query):
        if query == "问题一":
            return ("答案一", "其他")
        return ("其他", "答案二")


class StubRegistry:
    def get(self, model):
        return StubRetriever()


class EvaluationTests(TestCase):
    def test_ranking_metrics_are_computed_from_answer_positions(self):
        evaluator = QaEvaluator(registry=StubRegistry(), selector=StubSelector())

        payload = evaluator.run(models=[ModelType.RETRIEVAL], size=2)

        row = payload[ApiKey.MODELS][0]
        self.assertEqual(row[ApiKey.HIT_AT_1], 0.5)
        self.assertEqual(row[ApiKey.HIT_AT_3], 1.0)
        self.assertEqual(row[ApiKey.MRR_AT_3], 0.75)
        self.assertEqual(row[ApiKey.PRECISION_AT_3], 0.3333)
        self.assertEqual(row[ApiKey.RECALL_AT_3], 1.0)
        self.assertEqual(row[ApiKey.F1_AT_3], 0.5)
        self.assertEqual(row[ApiKey.COVERAGE], 1.0)

    def test_analysis_api_uses_persisted_evaluation_contract(self):
        response = self.client.get(reverse(RouteName.ANALYSIS_DATA))

        self.assertEqual(response.status_code, 200)
        self.assertIn(ApiKey.MODELS, response.json())
        self.assertIn(ApiKey.DATASET, response.json())


class StaticAssetTests(SimpleTestCase):
    def test_analysis_renders_all_ranking_metrics(self):
        source = (Path(__file__).resolve().parent / StaticPath.ANALYSIS_JS).read_text(encoding="utf-8")
        metrics = (ApiKey.PRECISION_AT_3, ApiKey.RECALL_AT_3, ApiKey.F1_AT_3)

        for metric in metrics:
            token = f"AnalysisKey.{metric.name}"
            self.assertIn(f"this.cell(row, MetricFormatter.ratio(item[{token}]))", source)


class MultimodalEvaluationTests(TestCase):
    def test_all_input_modes_share_real_answer_ranking_boundary(self):
        payload = MultimodalEvaluator(registry=StubRegistry(), selector=StubSelector()).run(size=2)

        rows = payload[MultimodalKey.MODES]
        self.assertEqual(len(rows), 3)
        self.assertTrue(all(row[ApiKey.HIT_AT_3] == 1.0 for row in rows))
        self.assertEqual({row[ApiKey.INPUT_TYPE] for row in rows}, set(InputType))
