import openpyxl
import pandas as pd
from sparkai.core.messages import ChatMessage
from sparkai.errors import SparkAIConnectionError
from sparkai.llm.llm import ChatSparkLLM, ChunkPrintHandler

from config import SparkConfig


def create_spark_client():
    cfg = SparkConfig.load()
    cfg.require()
    return ChatSparkLLM(
        spark_api_url=cfg.url,
        spark_app_id=cfg.app_id,
        spark_api_key=cfg.key,
        spark_api_secret=cfg.secret,
        spark_llm_domain=cfg.domain,
        streaming=False,
    )


def generate_qa_pairs(comment, spark_client):
    messages = [ChatMessage(role="user", content=comment)]
    response = ask_to_spark([messages], spark_client)
    if response is None:
        return None
    response_text = response.generations.pop().pop().text
    qa_pairs = extract_qa_pairs(response_text)
    return qa_pairs


def ask_to_spark(message_list, spark_client):
    handler = ChunkPrintHandler()
    try:
        response = spark_client.generate(message_list, callbacks=[handler])
    except SparkAIConnectionError as e:
        print(e)
        return None
    return response


def extract_qa_pairs(content):
    from re import findall
    question_pattern = "问题[:：] ?(.*)"
    answer_pattern = "答案[:：] ?(.*)"
    questions = findall(question_pattern, content)
    answers = findall(answer_pattern, content)
    qa_pairs = [{"question": q, "answer": a} for q, a in zip(questions, answers)]
    return qa_pairs


def process_files():
    index = 1
    while True:
        file_path = f"data/comments_test_{index}.xlsx"
        try:
            workbook = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
        except FileNotFoundError:
            break  # 当文件不存在时结束循环

        spark_client = create_spark_client()
        output_data = []
        now_title = ''
        for sheet in workbook:
            comments = []
            for row in sheet.iter_rows(min_row=2 if index != 1 else 1, values_only=True):
                if not now_title:
                    now_title = row[1]
                if len(' '.join(comments) + ' ' + row[4]) > 3600 or row[1] != now_title:
                    qa_pairs = generate_qa_pairs('。'.join(comments), spark_client)
                    if qa_pairs:
                        output_data.extend(qa_pairs)
                    comments = []
                    now_title = row[1]
                comments.append(row[4])
            if comments:
                qa_pairs = generate_qa_pairs(' '.join(comments), spark_client)
                if qa_pairs:
                    output_data.extend(qa_pairs)

        pd.DataFrame(output_data).to_csv(f"QA_{index}.csv", index=False)
        index += 1


if __name__ == '__main__':
    process_files()
