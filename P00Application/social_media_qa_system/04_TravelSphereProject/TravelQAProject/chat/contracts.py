import base64
import binascii
import json
from dataclasses import dataclass

from .constants import ApiKey, ApiStatus, ErrorCode, ImageRule, ImageValue, InputType, ModelType
from .errors import InvalidRequest


@dataclass(frozen=True)
class QueryRequest:
    input_type: InputType
    model: ModelType
    data: str

    @classmethod
    def parse(cls, body):
        try:
            raw = json.loads(body)
        except (TypeError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise InvalidRequest(ErrorCode.INVALID_JSON, "请求体必须是有效 JSON") from exc
        if not isinstance(raw, dict):
            raise InvalidRequest(ErrorCode.INVALID_JSON, "请求体必须是 JSON 对象")
        try:
            input_type = InputType(raw.get(ApiKey.INPUT_TYPE))
        except (TypeError, ValueError) as exc:
            raise InvalidRequest(ErrorCode.INVALID_INPUT, "不支持的输入类型") from exc
        try:
            model = ModelType(raw.get(ApiKey.MODEL))
        except (TypeError, ValueError) as exc:
            raise InvalidRequest(ErrorCode.INVALID_MODEL, "不支持的问答模型") from exc
        data = raw.get(ApiKey.DATA)
        if not isinstance(data, str) or not data.strip():
            raise InvalidRequest(ErrorCode.EMPTY_DATA, "输入内容不能为空")
        if input_type is InputType.IMAGE:
            try:
                data = ImagePayload.parse(data)
            except ValueError as exc:
                raise InvalidRequest(ErrorCode.INVALID_IMAGE, str(exc)) from exc
        return cls(input_type=input_type, model=model, data=data.strip())


class ImagePayload:
    types = {ImageValue.PNG, ImageValue.JPEG, ImageValue.WEBP, ImageValue.GIF}

    @classmethod
    def parse(cls, value):
        data = value.strip()
        if data.startswith(ImageValue.DATA_PREFIX):
            if ImageValue.BASE64_MARKER not in data:
                raise ValueError("图片必须使用 Base64 data URL")
            head, data = data.split(ImageValue.BASE64_MARKER, 1)
            mime = head.removeprefix(ImageValue.DATA_PREFIX).lower()
            if mime not in cls.types:
                raise ValueError("不支持的图片格式")
        if len(data) > ImageRule.MAX_BASE64_CHARS:
            raise ValueError("图片不能超过 4 MiB")
        try:
            raw = base64.b64decode(data, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise ValueError("图片 Base64 数据无效") from exc
        if not raw:
            raise ValueError("图片内容为空")
        if len(raw) > ImageRule.MAX_BYTES:
            raise ValueError("图片不能超过 4 MiB")
        return data


@dataclass(frozen=True)
class QueryResult:
    request: QueryRequest
    query: str
    answers: tuple

    def payload(self):
        return {
            ApiKey.STATUS: int(ApiStatus.OK),
            ApiKey.RESPONSE: list(self.answers),
            ApiKey.INPUT_TYPE: self.request.input_type,
            ApiKey.MODEL: self.request.model,
            ApiKey.QUERY: self.query,
        }
