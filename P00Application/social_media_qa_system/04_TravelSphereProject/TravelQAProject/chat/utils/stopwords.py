from pathlib import Path

from chat.constants import DataAsset


def load_stopwords(filepath):
    with open(filepath, 'r', encoding='utf-8') as file:
        stopwords = set([line.strip() for line in file])
    return stopwords


STOPWORDS = load_stopwords(Path(__file__).parent / DataAsset.DIR / DataAsset.STOPWORDS)
