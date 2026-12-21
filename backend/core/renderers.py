from rest_framework.renderers import JSONRenderer


class APIJSONRenderer(JSONRenderer):
    """为有正文的 DRF JSON 响应添加统一结构，保留原 HTTP 状态。"""

    def render(self, data, accepted_media_type=None, renderer_context=None):
        response = (renderer_context or {}).get("response")

        if response is None:
            return super().render(
                data, accepted_media_type, renderer_context
            )

        code = response.status_code

        # 不需要返回正文的响应
        if code < 200 or code in (204, 205, 304):
            return b""

        # 重定向响应保持原有格式
        if 300 <= code < 400:
            return super().render(
                data, accepted_media_type, renderer_context
            )

        # 判断请求是否成功
        success = 200 <= code < 300

        # 构建统一响应格式
        body = {
            "code": code,
            "message": "请求成功" if success else "请求失败",
            "data": data if success else None,
            "errors": data if 400 <= code < 500 else None,
        }

        return super().render(
            body, accepted_media_type, renderer_context
        )