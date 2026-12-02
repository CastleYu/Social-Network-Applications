from .constants import ApiKey, ApiStatus, ErrorCode


class ApiError(Exception):
    def __init__(self, code, message, status=ApiStatus.BAD_REQUEST):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status

    def payload(self):
        return {
            ApiKey.STATUS: int(self.status),
            ApiKey.RESPONSE: [],
            ApiKey.CODE: self.code,
            ApiKey.MESSAGE: self.message,
        }


class InvalidRequest(ApiError):
    pass


class DependencyUnavailable(ApiError):
    def __init__(self, code, message):
        super().__init__(code, message, ApiStatus.UNAVAILABLE)


class InternalError(ApiError):
    def __init__(self):
        super().__init__(ErrorCode.INTERNAL, "服务暂时不可用", ApiStatus.ERROR)
