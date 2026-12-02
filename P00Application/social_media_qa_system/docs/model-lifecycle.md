# 问答模型生命周期

## 运行边界

- Web 请求只读取本地模型，不在用户请求中隐式下载或训练。
- 基础模型默认位于 `model_cache/base`，微调模型默认位于 `model_cache/fine-tuned`。
- `model_cache/` 不进入 Git；模型产物由管理命令可复现生成。
- 路径可通过 `QA_BASE_MODEL_PATH` 与 `QA_FINE_MODEL_PATH` 覆盖。

## 准备基础模型

```powershell
.venv\Scripts\python.exe -B 04_TravelSphereProject\TravelQAProject\manage.py prepare_qa_model
```

该命令从公开的 `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` 下载权重并保存到本地缓存。重复执行会复用完整产物；只有传入 `--force` 才重新准备。

## 微调

```powershell
.venv\Scripts\python.exe -B 04_TravelSphereProject\TravelQAProject\manage.py train_qa_model --size 1000 --epochs 1 --batch 8
```

训练数据来自数据库 `chat_questionanswer`，使用真实旅游问题与回答构造 Multiple Negatives Ranking Loss。命令会保存模型和 `training_metadata.json`。资源受限环境可先用 `--size 128` 验证链路，再扩大样本和轮次。

## 验收

模型只有在目录中存在实际权重时才被视为可用。基础模型或微调模型缺失时，API 返回结构化 `503 model_unavailable`，不会返回空结果或伪造答案。
