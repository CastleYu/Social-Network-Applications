from enum import IntEnum, StrEnum


class ApiKey(StrEnum):
    STATUS = "status"
    RESPONSE = "response"
    INPUT_TYPE = "input_type"
    MODEL = "model"
    DATA = "data"
    QUERY = "query"
    CODE = "code"
    MESSAGE = "message"
    DESCRIPTION = "description"
    NAME = "name"
    SERVICE = "service"
    DATABASE = "database"
    QA_COUNT = "qa_count"
    MODELS = "models"
    DATASET = "dataset"
    GENERATED_AT = "generated_at"
    SAMPLE_SIZE = "sample_size"
    HIT_AT_1 = "hit_at_1"
    HIT_AT_3 = "hit_at_3"
    MRR_AT_3 = "mrr_at_3"
    PRECISION_AT_3 = "precision_at_3"
    RECALL_AT_3 = "recall_at_3"
    F1_AT_3 = "f1_at_3"
    COVERAGE = "coverage"
    MEAN_LATENCY_MS = "mean_latency_ms"
    P95_LATENCY_MS = "p95_latency_ms"
    POSITIVE_COUNT = "positive_count"
    NEGATIVE_COUNT = "negative_count"
    METRIC_NOTE = "metric_note"
    ERROR = "error"
    MULTIMODAL = "multimodal"


class ApiStatus(IntEnum):
    OK = 200
    BAD_REQUEST = 400
    METHOD_NOT_ALLOWED = 405
    ERROR = 500
    UNAVAILABLE = 503


class ApiState(StrEnum):
    OK = "ok"
    ERROR = "error"


class EvaluationState(StrEnum):
    READY = "ready"
    UNAVAILABLE = "unavailable"


class HttpMethod(StrEnum):
    POST = "post"
    OPTIONS = "options"


class InputType(StrEnum):
    TEXT = "text_input"
    SPEECH = "speech_input"
    IMAGE = "image_input"


class ModelType(StrEnum):
    RETRIEVAL = "retrieval_model"
    MACHINE_LEARNING = "ml_model"
    FINE_TUNING = "fine_tuning_model"


class ModelLabel(StrEnum):
    RETRIEVAL = "字符检索"
    MACHINE_LEARNING = "MiniLM 语义检索"
    FINE_TUNING = "监督微调 MiniLM"


class ErrorCode(StrEnum):
    INVALID_JSON = "invalid_json"
    INVALID_INPUT = "invalid_input"
    INVALID_MODEL = "invalid_model"
    EMPTY_DATA = "empty_data"
    MODEL_UNAVAILABLE = "model_unavailable"
    OCR_UNAVAILABLE = "ocr_unavailable"
    INVALID_IMAGE = "invalid_image"
    INTERNAL = "internal_error"


class QueryLimit(IntEnum):
    ANSWERS = 3
    TEXT_CANDIDATES = 800
    SEMANTIC_CANDIDATES = 400


class ModelKind(StrEnum):
    BASE = "base"
    FINE_TUNED = "fine_tuned"


class ModelAsset(StrEnum):
    BASE_ID = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    BASE_DIR = "base"
    FINE_TUNED_DIR = "fine-tuned"
    CACHE_DIR = "model_cache"
    HF_CACHE_DIR = "hf"
    WEIGHT_GLOB = "*.safetensors"
    LEGACY_WEIGHT = "pytorch_model.bin"
    META_FILE = "training_metadata.json"


class ModelEnv(StrEnum):
    BASE_PATH = "QA_BASE_MODEL_PATH"
    FINE_TUNED_PATH = "QA_FINE_MODEL_PATH"
    HF_TOKEN = "HF_TOKEN"


class EvaluationAsset(StrEnum):
    DIR = "evaluation"
    LATEST = "latest.json"
    DATA_DIR = "baselines"
    BASELINE = "evaluation-baseline.json"
    MULTIMODAL_LATEST = "multimodal-latest.json"
    MULTIMODAL_BASELINE = "multimodal-baseline.json"


class EvaluationDefault(IntEnum):
    SIZE = 30


class DataAsset(StrEnum):
    DIR = "data"
    STOPWORDS = "stopwords.txt"


class DataPath(StrEnum):
    CRAWLER = "01_DataCrawler/携程爬取/data"
    CRAWLER_BACKUP = "01_DataCrawler/携程爬取/备份/data"
    COMMENT_SHARDS = "04_TravelSphereProject/data_generator/qa_pair_gen/data"
    ARTIFACT_DIR = "artifacts/manifests"
    LATEST_MANIFEST = "data-latest.json"
    BASELINE_DIR = "baselines"
    BASELINE_MANIFEST = "data-manifest.json"


class DataColumn(StrEnum):
    ID = "ID"
    TITLE = "title"
    DATE = "date"
    SCORE = "score"
    COMMENT = "comment"
    TAG = "tag"
    VALUE = "评价值"


class DataRule(IntEnum):
    MIN_ROWS = 100000


class DataValue(StrEnum):
    COMMENT_GLOB = "comments_*.xlsx"
    CRAWLER_GLOB = "*.xls"
    CUT_SEPARATOR = ","


class ManifestKey(StrEnum):
    GENERATED_AT = "generated_at"
    REQUIREMENT_MIN_ROWS = "requirement_min_rows"
    REQUIREMENT_MET = "requirement_met"
    CRAWLER = "crawler"
    COMMENTS = "comments"
    DATABASE = "database"
    FILES = "files"
    ROWS = "rows"
    BYTES = "bytes"
    SHA256 = "sha256"
    HEADER = "header"
    PATH = "path"
    CURRENT_FILES = "current_files"
    BACKUP_FILES = "backup_files"
    UNIQUE_FILES = "unique_files"
    QA = "qa"
    INDEX = "index"
    EVALUATION = "evaluation"
    SPOTS = "spots"
    SOURCE_ROWS = "source_rows"
    TERMS = "terms"
    POSTINGS = "postings"
    APPLIED = "applied"
    MANIFEST = "manifest"


class Aspect(StrEnum):
    SERVICE = "服务"
    TICKET = "票价"
    TRANSPORT = "交通"
    SCENERY = "景观"
    FACILITY = "设施"
    CROWD = "客流"
    FOOD = "餐饮"
    STAY = "住宿"


class AspectKeywords:
    ITEMS = {
        Aspect.SERVICE: ("服务", "工作人员", "态度", "管理"),
        Aspect.TICKET: ("门票", "票价", "价格", "收费"),
        Aspect.TRANSPORT: ("交通", "公交", "自驾", "停车", "地铁", "索道"),
        Aspect.SCENERY: ("景色", "风景", "拍照", "漂亮", "景观"),
        Aspect.FACILITY: ("设施", "厕所", "卫生", "安全"),
        Aspect.CROWD: ("人多", "排队", "拥挤", "旺季"),
        Aspect.FOOD: ("餐饮", "美食", "吃饭"),
        Aspect.STAY: ("酒店", "住宿", "民宿"),
    }


class EntityType(StrEnum):
    SPOT = "spot"
    ASPECT = "aspect"


class RelationType(StrEnum):
    HAS_ASPECT = "HAS_ASPECT"


class AnalysisPath(StrEnum):
    ARTIFACT_DIR = "artifacts/analysis"
    GRAPH = "knowledge-graph.json"
    SUMMARY = "analysis-summary.json"
    SCATTER = "cluster-scatter.png"
    WORDCLOUD = "wordcloud-cluster-{cluster}.png"
    FONT = "03_DataAnalysis&Visualization/聚类分析/ClusterAnalysis/simsun.ttc"


class AnalysisKey(StrEnum):
    NODES = "nodes"
    EDGES = "edges"
    ID = "id"
    NAME = "name"
    PATH = "path"
    TYPE = "type"
    SOURCE = "source"
    TARGET = "target"
    RELATION = "relation"
    WEIGHT = "weight"
    GRAPH = "graph"
    CLUSTERING = "clustering"
    NODE_COUNT = "node_count"
    EDGE_COUNT = "edge_count"
    RECORD_COUNT = "record_count"
    CLUSTERS = "clusters"
    CLUSTER = "cluster"
    SIZE = "size"
    TOP_TERMS = "top_terms"
    INERTIA = "inertia"
    SILHOUETTE = "silhouette"
    OUTPUTS = "outputs"


class AnalysisRule(IntEnum):
    LIMIT = 3000
    CLUSTERS = 3
    SEED = 42
    MAX_FEATURES = 5000
    TOP_TERMS = 12
    SILHOUETTE_SAMPLE = 1000


class AnalysisField(StrEnum):
    SPOT = "spot_name"
    QUESTION = "question"
    ANSWER = "answer"
    CUTS = "cuts"


class AnalysisOption(StrEnum):
    LIMIT = "limit"
    CLUSTERS = "clusters"
    OUTPUT = "output"
    NEO4J = "neo4j"
    CLEAR_NEO4J = "clear_neo4j"


class ImageRule(IntEnum):
    MAX_BYTES = 4 * 1024 * 1024
    MAX_BASE64_CHARS = (MAX_BYTES * 4 // 3) + 8


class ImageValue(StrEnum):
    DATA_PREFIX = "data:"
    BASE64_MARKER = ";base64,"
    PNG = "image/png"
    JPEG = "image/jpeg"
    WEBP = "image/webp"
    GIF = "image/gif"
    FIXTURE = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="


class MultimodalKey(StrEnum):
    MODES = "modes"
    MODEL = "model"
    BOUNDARY = "boundary"
    NOTE = "note"


class MultimodalLabel(StrEnum):
    TEXT = "文本输入"
    SPEECH = "语音转写"
    IMAGE = "图片 OCR"


class MultimodalBoundary(StrEnum):
    TEXT = "HTTP 请求到真实检索答案"
    SPEECH = "浏览器转写文本到真实检索答案"
    IMAGE = "固定 OCR 文本桩到真实检索答案"


class MultimodalNote(StrEnum):
    TEXT = "服务端链路已真实评估。"
    SPEECH = "未评估浏览器、麦克风和语音识别服务本身。"
    IMAGE = "未配置外部 OCR 凭据，未评估图片文字识别准确率。"


class ProjectPath(StrEnum):
    ROOT = "artifacts/project-run"
    DATA = "data-manifest.json"
    ANALYSIS = "analysis"
    EVALUATION = "evaluation.json"
    MULTIMODAL = "multimodal.json"
    SUMMARY = "project-run.json"


class ProjectKey(StrEnum):
    DATA = "data"
    ANALYSIS = "analysis"
    EVALUATION = "evaluation"
    MULTIMODAL = "multimodal"
    OUTPUT_ROOT = "output_root"
    QUICK = "quick"


class ProjectOption(StrEnum):
    SIZE = "size"
    LIMIT = "limit"
    CLUSTERS = "clusters"
    OUTPUT = "output"
    APPLY_INDEX = "apply_index"
    QUICK = "quick"


class CrawlerPath(StrEnum):
    SOURCE = "01_DataCrawler/携程爬取/code/景点网址.txt"
    OUTPUT = "01_DataCrawler/携程爬取/data"
    SUMMARY = "crawl-summary.json"


class CrawlerSelector(StrEnum):
    PAGINATION = ".ant-pagination"
    NEXT = ".ant-pagination-next"
    TIME = ".commentTime"
    IP = ".ipContent"
    SCORE = ".averageScore"
    COMMENT = ".commentDetail"
    LIKE = ".toolsItem"


class CrawlerColumn(StrEnum):
    DATE = "日期"
    IP = "ip属地"
    SCORE = "评分"
    COMMENT = "评论"
    LIKE = "赞"


class CrawlerKey(StrEnum):
    SPOTS = "spots"
    SAVED = "saved"
    SKIPPED = "skipped"
    FAILED = "failed"
    ROWS = "rows"
    NAME = "name"
    URL = "url"
    PATH = "path"
    ERROR = "error"
    STATE = "state"


class CrawlerRule(IntEnum):
    WAIT_SECONDS = 12


class CrawlerValue(StrEnum):
    RESULT = "result_{name}.xls"
    PART = "result_{name}.part.xls"


class GenerationPath(StrEnum):
    ROOT = "artifacts/generated-qa"
    PAIRS = "qa-pairs.jsonl"
    SUMMARY = "generation-summary.json"


class GenerationKey(StrEnum):
    QUESTION = "question"
    ANSWER = "answer"
    TITLE = "title"
    SOURCE = "source"
    BATCH_ID = "batch_id"
    PLANNED = "planned"
    GENERATED = "generated"
    SKIPPED = "skipped"
    FAILED = "failed"
    IMPORTED = "imported"
    DUPLICATES = "duplicates"
    APPLIED = "applied"
    OUTPUT = "output"
    ERROR = "error"
    PATH = "path"


class GenerationOption(StrEnum):
    SOURCE = "source"
    OUTPUT = "output"
    MAX_BATCHES = "max_batches"
    DRY_RUN = "dry_run"
    APPLY = "apply"


class GenerationColumn(IntEnum):
    TITLE = 1
    COMMENT = 4


class GenerationRule(IntEnum):
    MAX_CHARS = 3200
    BULK_SIZE = 500


class SparkEnv(StrEnum):
    URL = "SPARKAI_URL"
    APP_ID = "SPARKAI_APP_ID"
    SECRET = "SPARKAI_API_SECRET"
    KEY = "SPARKAI_API_KEY"
    DOMAIN = "SPARKAI_DOMAIN"


class SparkDefault(StrEnum):
    URL = "wss://spark-api.xf-yun.com/v3.5/chat"
    DOMAIN = "generalv3.5"


class GenerationPrompt(StrEnum):
    TEMPLATE = "请基于以下同一景点的游客评论生成可由评论直接支持的旅游问答。每组严格输出两行：问题：... 和 答案：...；不要编造评论中没有的信息。景点：{title}\n评论：{comments}"


class GraphEnv(StrEnum):
    URI = "NEO4J_URI"
    USER = "NEO4J_USER"
    PASSWORD = "NEO4J_PASSWORD"


class GraphQuery(StrEnum):
    CLEAR = "MATCH (n:TravelEntity) DETACH DELETE n"
    NODE = "MERGE (n:TravelEntity {id: $id}) SET n.name = $name, n.type = $type"
    EDGE = "MATCH (a:TravelEntity {id: $source}), (b:TravelEntity {id: $target}) MERGE (a)-[r:HAS_ASPECT]->(b) SET r.weight = $weight"


class TemplateName(StrEnum):
    CHAT = "chat/chat.html"
    ANALYSIS = "chat/analysis_page.html"


class Route(StrEnum):
    CHAT = ""
    RESPONSE = "api/get_response/"
    HEALTH = "api/health/"
    ANALYSIS = "analysis/"
    ANALYSIS_DATA = "get_analysis_data/"
    EVALUATE = "evaluate/"


class RouteName(StrEnum):
    CHAT = "chat_view"
    RESPONSE = "get_response"
    HEALTH = "health"
    ANALYSIS = "analysis_page"
    ANALYSIS_DATA = "get_analysis_data"
    EVALUATE = "evaluate"


class StaticPath(StrEnum):
    ANALYSIS_JS = "static/js/analysis.js"


class OcrEnv(StrEnum):
    URL = "OCR_API_URL"
    TOKEN = "OCR_API_TOKEN"
    LICENSE = "OCR_API_LICENSE_URL"
    LANGUAGE = "OCR_API_LANGUAGE"
    TIMEOUT = "OCR_API_TIMEOUT"


class OcrDefault(StrEnum):
    URL = "https://eolink.o.apispace.com/ocrbase/ocr/v1/base"
    LANGUAGE = "CHN_ENG"
    TIMEOUT = "15"


class OcrKey(StrEnum):
    IMAGE = "image"
    URL = "url"
    PDF = "pdf"
    LANGUAGE = "language"
    TOKEN = "X-APISpace-Token"
    CONTENT_TYPE = "Content-Type"
    JSON = "application/json"
    WORDS = "words_result"
    WORD = "word"


class Sql(StrEnum):
    SELECT_ONE = "SELECT 1"
