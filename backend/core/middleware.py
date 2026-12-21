"""处理没有进入 DRF 视图的 API 错误，例如未匹配的 /api/ 路径。"""

from .exceptions import MESSAGES
from .renderers import APIJSONRenderer


class APIErrorMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        code = response.status_code
        media_type = response.get("Content-Type", "").split(";")[0].strip().lower()

        # 不改动普通页面、重定向、流式响应和已经处理好的 JSON。
        if (
            not request.path_info.startswith("/api/")
            or code < 400
            or response.streaming
            or media_type not in {"text/html", "text/plain"}
        ):
            return response

        # 沿用原状态码、响应头和 06.2 的统一 JSON 格式。
        detail = MESSAGES.get(code, "请求失败。")
        response.content = APIJSONRenderer().render(
            {"detail": detail}, renderer_context={"response": response}
        )
        response["Content-Type"] = "application/json"
        response["Content-Length"] = str(len(response.content))
        return response
