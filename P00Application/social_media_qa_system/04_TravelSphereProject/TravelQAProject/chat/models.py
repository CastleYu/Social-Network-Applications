from django.db import models


# Create your models here.
class QuestionAnswer(models.Model):
    question = models.TextField()  # 问题
    answer = models.TextField()  # 回答
    cuts = models.TextField()  # 问题的分词

    def __str__(self):
        return self.question


# 对QA的问题文本的倒排索引
class InvertedIndex(models.Model):
    cut = models.TextField()  # 词
    ids = models.TextField()  # 对应的条目id，用","分隔

    def __str__(self):
        return self.cut


#  景点名的统计
class Spots(models.Model):
    spot_name = models.TextField()

    def __str__(self):
        return self.spot_name


# 评估数据集
class EvaluationQuestionAnswer(models.Model):
    question = models.TextField()  # 问题
    answer = models.TextField()  # 回答
    label = models.IntegerField()  # 标签 (1 表示正确答案, 0 表示错误答案)
    score = models.FloatField(default=0.0)

    def __str__(self):
        return self.question


class NewEvaluationQuestionAnswer(models.Model):
    question = models.TextField()
    answer = models.TextField()
    label = models.IntegerField()
