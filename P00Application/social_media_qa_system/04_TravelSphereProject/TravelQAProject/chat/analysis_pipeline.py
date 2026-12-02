import json
import os
from collections import Counter, defaultdict
from pathlib import Path

from django.conf import settings

from .constants import (
    AnalysisKey,
    AnalysisField,
    AnalysisPath,
    AnalysisRule,
    AspectKeywords,
    EntityType,
    GraphEnv,
    GraphQuery,
    RelationType,
    DataValue,
)
from .models import QuestionAnswer, Spots


class AnalysisPaths:
    def __init__(self, root=None):
        self.repo = Path(settings.BASE_DIR).parents[1]
        self.root = Path(root) if root else self.repo / AnalysisPath.ARTIFACT_DIR

    def make(self):
        self.root.mkdir(parents=True, exist_ok=True)
        return self.root

    def file(self, name):
        return self.make() / name

    def font(self):
        return self.repo / AnalysisPath.FONT


class SpotMatcher:
    def __init__(self, names=None):
        values = names if names is not None else Spots.objects.values_list(AnalysisField.SPOT, flat=True)
        valid = {str(name).strip() for name in values if self._valid(name)}
        self.groups = defaultdict(list)
        for name in sorted(valid, key=lambda item: (-len(item), item)):
            self.groups[name[0]].append(name)

    @staticmethod
    def _valid(name):
        value = str(name).strip() if name is not None else ""
        return len(value) > 1 and value.lower() != "title"

    def match(self, text):
        found = []
        for char in set(text):
            for name in self.groups.get(char, ()):
                if name in text:
                    found.append(name)
        return tuple(sorted(set(found), key=lambda item: (-len(item), item)))


class AspectMatcher:
    @staticmethod
    def match(text):
        return tuple(
            aspect
            for aspect, words in AspectKeywords.ITEMS.items()
            if any(word in text for word in words)
        )


class GraphBuilder:
    def __init__(self, spots=None, aspects=None):
        self.spots = spots or SpotMatcher()
        self.aspects = aspects or AspectMatcher()

    def build(self, limit=AnalysisRule.LIMIT):
        weights = Counter()
        records = QuestionAnswer.objects.only(AnalysisField.QUESTION, AnalysisField.ANSWER).order_by("id")[:limit]
        count = 0
        for record in records:
            count += 1
            text = f"{record.question} {record.answer}"
            names = self.spots.match(text)
            aspects = self.aspects.match(text)
            for name in names:
                for aspect in aspects:
                    weights[(name, aspect.value)] += 1

        spot_names = sorted({source for source, _ in weights})
        aspect_names = sorted({target for _, target in weights})
        nodes = [self._node(name, EntityType.SPOT) for name in spot_names]
        nodes.extend(self._node(name, EntityType.ASPECT) for name in aspect_names)
        edges = [
            {
                AnalysisKey.SOURCE: self._id(EntityType.SPOT, source),
                AnalysisKey.TARGET: self._id(EntityType.ASPECT, target),
                AnalysisKey.RELATION: RelationType.HAS_ASPECT,
                AnalysisKey.WEIGHT: weight,
            }
            for (source, target), weight in sorted(weights.items())
        ]
        return {
            AnalysisKey.RECORD_COUNT: count,
            AnalysisKey.NODES: nodes,
            AnalysisKey.EDGES: edges,
        }

    @classmethod
    def _node(cls, name, kind):
        return {
            AnalysisKey.ID: cls._id(kind, name),
            AnalysisKey.NAME: name,
            AnalysisKey.TYPE: kind,
        }

    @staticmethod
    def _id(kind, name):
        return f"{kind.value}:{name}"


class JsonStore:
    @staticmethod
    def save(payload, path):
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return path


class Neo4jStore:
    def write(self, graph, clear=False):
        from neo4j import GraphDatabase

        values = {item.value: os.getenv(item) for item in GraphEnv}
        missing = [name for name, value in values.items() if not value]
        if missing:
            raise ValueError(f"Neo4j 环境变量未配置: {', '.join(missing)}")
        with GraphDatabase.driver(
            values[GraphEnv.URI],
            auth=(values[GraphEnv.USER], values[GraphEnv.PASSWORD]),
        ) as driver:
            driver.verify_connectivity()
            with driver.session() as session:
                if clear:
                    session.run(GraphQuery.CLEAR)
                for node in graph[AnalysisKey.NODES]:
                    session.run(
                        GraphQuery.NODE,
                        id=node[AnalysisKey.ID],
                        name=node[AnalysisKey.NAME],
                        type=node[AnalysisKey.TYPE],
                    )
                for edge in graph[AnalysisKey.EDGES]:
                    session.run(
                        GraphQuery.EDGE,
                        source=edge[AnalysisKey.SOURCE],
                        target=edge[AnalysisKey.TARGET],
                        weight=edge[AnalysisKey.WEIGHT],
                    )


class ClusterAnalyzer:
    def __init__(self, paths):
        self.paths = paths

    def run(self, limit=AnalysisRule.LIMIT, clusters=AnalysisRule.CLUSTERS):
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import numpy as np
        from sklearn.cluster import MiniBatchKMeans
        from sklearn.decomposition import TruncatedSVD
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics import silhouette_score
        from wordcloud import WordCloud

        records = list(QuestionAnswer.objects.only(AnalysisField.CUTS).order_by("id")[:limit])
        texts = [record.cuts for record in records]
        if len(texts) < clusters:
            raise ValueError("聚类记录数不能少于聚类数")
        vectorizer = TfidfVectorizer(
            tokenizer=CutTokenizer.split,
            token_pattern=None,
            lowercase=False,
            min_df=2,
            max_features=AnalysisRule.MAX_FEATURES,
        )
        matrix = vectorizer.fit_transform(texts)
        model = MiniBatchKMeans(
            n_clusters=clusters,
            random_state=AnalysisRule.SEED,
            batch_size=256,
            n_init="auto",
        )
        labels = model.fit_predict(matrix)
        coords = TruncatedSVD(n_components=2, random_state=AnalysisRule.SEED).fit_transform(matrix)
        scatter = self.paths.file(AnalysisPath.SCATTER)
        plt.figure(figsize=(9, 6))
        plt.scatter(coords[:, 0], coords[:, 1], c=labels, cmap="tab10", s=10, alpha=0.7)
        plt.title("Travel QA TF-IDF Clusters")
        plt.xlabel("SVD 1")
        plt.ylabel("SVD 2")
        plt.tight_layout()
        plt.savefig(scatter, dpi=160)
        plt.close()

        terms = vectorizer.get_feature_names_out()
        groups = []
        outputs = [scatter.name]
        for cluster in range(clusters):
            indexes = np.flatnonzero(labels == cluster)
            ranked = model.cluster_centers_[cluster].argsort()[::-1][: AnalysisRule.TOP_TERMS]
            top = [terms[index] for index in ranked]
            words = " ".join(word for index in indexes for word in CutTokenizer.split(texts[index]))
            cloud = self.paths.file(AnalysisPath.WORDCLOUD.format(cluster=cluster))
            WordCloud(
                width=1000,
                height=650,
                background_color="white",
                font_path=str(self.paths.font()),
                random_state=AnalysisRule.SEED,
            ).generate(words or "旅游 问答").to_file(cloud)
            outputs.append(cloud.name)
            groups.append(
                {
                    AnalysisKey.CLUSTER: cluster,
                    AnalysisKey.SIZE: int(len(indexes)),
                    AnalysisKey.TOP_TERMS: top,
                }
            )

        sample = min(len(texts), AnalysisRule.SILHOUETTE_SAMPLE)
        score = silhouette_score(matrix[:sample], labels[:sample], metric="cosine")
        return {
            AnalysisKey.RECORD_COUNT: len(texts),
            AnalysisKey.CLUSTERS: groups,
            AnalysisKey.INERTIA: round(float(model.inertia_), 6),
            AnalysisKey.SILHOUETTE: round(float(score), 6),
            AnalysisKey.OUTPUTS: outputs,
        }


class CutTokenizer:
    @staticmethod
    def split(text):
        return tuple(
            word.strip()
            for word in text.split(DataValue.CUT_SEPARATOR)
            if len(word.strip()) > 1
        )


class AnalysisPipeline:
    def __init__(self, root=None):
        self.paths = AnalysisPaths(root)

    def run(self, limit=AnalysisRule.LIMIT, clusters=AnalysisRule.CLUSTERS, neo4j=False, clear=False):
        graph = GraphBuilder().build(limit)
        graph_path = JsonStore.save(graph, self.paths.file(AnalysisPath.GRAPH))
        if neo4j:
            Neo4jStore().write(graph, clear=clear)
        clustering = ClusterAnalyzer(self.paths).run(limit, clusters)
        summary = {
            AnalysisKey.GRAPH: {
                AnalysisKey.RECORD_COUNT: graph[AnalysisKey.RECORD_COUNT],
                AnalysisKey.NODE_COUNT: len(graph[AnalysisKey.NODES]),
                AnalysisKey.EDGE_COUNT: len(graph[AnalysisKey.EDGES]),
                AnalysisKey.OUTPUTS: [graph_path.name],
            },
            AnalysisKey.CLUSTERING: clustering,
        }
        summary_path = JsonStore.save(summary, self.paths.file(AnalysisPath.SUMMARY))
        return summary_path, summary
