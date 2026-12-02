import math
from collections import Counter

from Levenshtein import distance as levenshtein_distance


def sim_by_levenshtein(str1, str2):
    max_len = max(len(str1), len(str2))
    if max_len == 0:
        return 0
    return (1 - levenshtein_distance(str1, str2) / max_len) * 100


def sim_by_jaccard(str1, str2):
    set1 = set(str1)
    set2 = set(str2)
    intersection = set1.intersection(set2)
    union = set1.union(set2)
    if not union:
        return 100.0
    return len(intersection) / len(union) * 100


def sim_by_cosine(str1, str2):
    vec1 = Counter(str1)
    vec2 = Counter(str2)

    intersection = set(vec1.keys()) & set(vec2.keys())
    numerator = sum([vec1[x] * vec2[x] for x in intersection])

    sum1 = sum([vec1[x] ** 2 for x in vec1.keys()])
    sum2 = sum([vec2[x] ** 2 for x in vec2.keys()])
    denominator = math.sqrt(sum1) * math.sqrt(sum2)

    if not denominator:
        return 0.0
    else:
        return float(numerator) / denominator * 100


def sim_by_hamming(str1, str2):
    if len(str1) != len(str2):
        raise ValueError("Strings must be of the same length")
    if len(str1) == 0:
        return 100.0
    return (1 - sum(c1 != c2 for c1, c2 in zip(str1, str2)) / len(str1)) * 100


def sim_by_dice(str1, str2):
    set1 = set(str1)
    set2 = set(str2)
    intersection = set1.intersection(set2)
    if len(set1) + len(set2) == 0:
        return 100.0
    return 2 * len(intersection) / (len(set1) + len(set2)) * 100
