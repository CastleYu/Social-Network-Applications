# 多模态输入与评估边界

文本、语音转写和图片 OCR 最终都通过同一个 `QueryService` 调用所选问答模型。图片在浏览器和服务端均限制为 PNG、JPEG、WebP 或 GIF，解码后最大 4 MiB；服务端会剥离 data URL 前缀并校验 Base64，避免把任意超大字符串转发给 OCR 服务。

```powershell
.venv\Scripts\python.exe 04_TravelSphereProject\TravelQAProject\manage.py evaluate_multimodal --size 30
```

命令使用固定评估样本与真实字符检索器，对三个应用边界计算相同的答案命中指标：

- 文本：服务端输入到真实检索答案，属于完整服务端链路。
- 语音：从浏览器已经产出的转写文本到真实检索答案；不包含麦克风、浏览器 Web Speech 实现和语音服务准确率。
- 图片：用确定性 OCR 文本桩验证 OCR 输出到真实检索答案；不包含外部 OCR 准确率，因为仓库不保存访问凭据，当前环境也未配置服务。

因此该结果证明三种输入的应用编排一致，但不能替代设备兼容性、语音识别 WER 或图片 OCR 字符准确率测试。配置真实 OCR 后，还需用带标注图片集单独验收识别质量。
