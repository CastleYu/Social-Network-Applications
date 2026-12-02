from collections import Counter

import jieba

from .models import InvertedIndex, QuestionAnswer


class IndexCodec:
    @staticmethod
    def decode(raw):
        values = []
        for item in raw.replace("[", "").replace("]", "").split(","):
            try:
                values.append(int(item.strip()))
            except ValueError:
                continue
        return values


class QuestionRepository:
    def __init__(self):
        self._offset_cache = None

    def candidates(self, query, limit):
        words = {word.strip() for word in jieba.lcut(query) if word.strip()}
        rows = list(InvertedIndex.objects.filter(cut__in=words).only("ids"))
        if not rows:
            return list(QuestionAnswer.objects.filter(question__icontains=query)[:limit])

        offset = self._offset()
        counts = Counter()
        for row in rows:
            for item_id in IndexCodec.decode(row.ids):
                counts[item_id + offset] += 1
        ranked_ids = [item_id for item_id, _ in counts.most_common(limit)]
        records = QuestionAnswer.objects.in_bulk(ranked_ids)
        return [records[item_id] for item_id in ranked_ids if item_id in records]

    def _offset(self):
        if self._offset_cache is not None:
            return self._offset_cache
        first_id = QuestionAnswer.objects.order_by("id").values_list("id", flat=True).first()
        if first_id is None:
            return 0
        raw_values = InvertedIndex.objects.order_by("id").values_list("ids", flat=True)[:32]
        index_ids = [item for raw in raw_values for item in IndexCodec.decode(raw)]
        self._offset_cache = first_id if index_ids and min(index_ids) == 0 else 0
        return self._offset_cache
