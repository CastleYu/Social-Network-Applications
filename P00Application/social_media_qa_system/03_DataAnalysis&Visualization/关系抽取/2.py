import time
from test1 import*
import pandas as pd
import os
from py2neo import Graph, Node, Relationship
from config import GraphConfig

# Neo4j数据库连接信息
cfg = GraphConfig.load()
cfg.require()

# 创建Neo4j数据库连接对象
graph = Graph(cfg.uri, auth=(cfg.user, cfg.password))


# 创建 ExtractEvent 的实例
handler = ExtractEvent()

# 计时开始
start = time.time()

# 指定要读取的文件路径
file_path = "data.xlsx"  # 数据文件路径

# 从 Excel 文件中读取数据
data = pd.read_excel(file_path)

# 初始化计数器
total_comments = len(data['comment'])
processed_comments = 0

# 遍历评论内容
for comment in data['comment']:
    # 处理评论内容，得到SPO列表
    _, spos = handler.phrase_ip(comment)
    spos = [i for i in spos if i[0] and i[2]]  # 过滤掉空的SPO
    # # 将每个SPO作为一行添加到结果DataFrame中
    # for spo in spos:
    #     result_df = pd.concat([result_df, pd.DataFrame({'subject': [spo[0]], 'predicate': [spo[1]], 'object': [spo[2]]})], ignore_index=True)
    # 将每个SPO存入Neo4j数据库
    for spo in spos:
        subject_node = Node("Subject", name=spo[0])
        object_node = Node("Object", name=spo[2])
        predicate_rel = Relationship(subject_node, spo[1], object_node)
        graph.create(subject_node | object_node | predicate_rel)

    # 更新计数器
    processed_comments += 1

    # 每处理100条评论打印一次进度
    if processed_comments % 100 == 0:
        print(f"已处理 {processed_comments}/{total_comments} 条评论")

# # 将结果写入输出文件
# result_df.to_csv(output_file, index=False, encoding='GBK')

# 输出处理时间
print("处理完成，耗时：", time.time() - start, "秒")

# # 从 Excel 文件中读取数据
# data = pd.read_excel('data.xls')
#
#
#
# handler = ExtractEvent()
# start = time.time()
#
# # 逐行处理 Excel 中的评论内容
# for comment in data['comment']:
#     events, spos = handler.phrase_ip(comment)
#     spos = [i for i in spos if i[0] and i[2]]
#     for spo in spos:
#         print(spo)
#
# # 输出处理时间
# print("处理完成，耗时：", time.time() - start, "秒")

