import os

import requests

from ..constants import OcrDefault, OcrEnv, OcrKey
from ..contracts import ImagePayload


class OcrError(RuntimeError):
    pass


class OcrClient:
    def __init__(self):
        self.url = os.getenv(OcrEnv.URL, OcrDefault.URL).strip()
        self.token = os.getenv(OcrEnv.TOKEN, "").strip()
        self.license = os.getenv(OcrEnv.LICENSE, "").strip()
        self.lang = os.getenv(OcrEnv.LANGUAGE, OcrDefault.LANGUAGE).strip()
        self.timeout = float(os.getenv(OcrEnv.TIMEOUT, OcrDefault.TIMEOUT))

    def read(self, image):
        self._check()
        image = ImagePayload.parse(image)
        payload = {
            OcrKey.IMAGE: image,
            OcrKey.URL: self.license,
            OcrKey.PDF: "",
            OcrKey.LANGUAGE: self.lang,
        }
        headers = {
            OcrKey.TOKEN: self.token,
            OcrKey.CONTENT_TYPE: OcrKey.JSON,
        }
        try:
            response = requests.post(self.url, json=payload, headers=headers, timeout=self.timeout)
            response.raise_for_status()
        except requests.RequestException as exc:
            raise OcrError("OCR service request failed") from exc
        words = response.json().get(OcrKey.WORDS, [])
        text = "".join(item.get(OcrKey.WORD, "") for item in words).strip()
        if not text:
            raise OcrError("OCR service returned no text")
        return text

    def _check(self):
        if not self.url or not self.token or not self.license:
            raise OcrError("OCR service is not configured")
