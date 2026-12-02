import re

import jieba

from .stopwords import STOPWORDS


def cut_word(text):
    return list(jieba.cut(text, cut_all=False))


def get_doc_list_by_query(query, iindex_list, *args):
    # 对查询文本进行分词，并去除停用词
    query_cuts = [word for word in cut_word(query) if word not in STOPWORDS]
    item_list = iindex_list.objects.all()
    match_doc_set = set()

    for item in item_list:
        if item.cut in query_cuts:
            print(item.cut)
            if match_doc_set:
                match_doc_set = match_doc_set.intersection(set(item.ids.split(',')))
            else:
                match_doc_set = set(item.ids.split(','))

    return match_doc_set


def remove_emojis(text):
    # 定义 emoji 的正则表达式
    emoji_pattern = re.compile(
        "["
        "\U0001F600-\U0001F64F"  # 表情符号
        "\U0001F300-\U0001F5FF"  # 符号 & 物体
        "\U0001F680-\U0001F6FF"  # 交通 & 符号
        "\U0001F1E0-\U0001F1FF"  # 旗帜 (iOS)
        "]+", flags=re.UNICODE
    )
    return emoji_pattern.sub(r'', text)
