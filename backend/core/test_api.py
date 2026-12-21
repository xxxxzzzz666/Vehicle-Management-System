"""用项目实际中间件和渲染器检查 API 返回格式，禁止访问数据库。"""

from unittest.mock import patch

from django.test import SimpleTestCase


class APIResponseTests(SimpleTestCase):
    def test_health(self):
        response = self.client.get("/api/health/")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(set(body), {"code", "message", "data", "errors"})
        self.assertEqual((body["code"], body["message"]), (200, "请求成功"))
        self.assertIsNone(body["errors"])
        self.assertEqual(body["data"]["status"], "ok")
        self.assertEqual(body["data"]["service"], "车辆管理系统")
        self.assertTrue(body["data"]["time"].endswith("+08:00"))

    def test_missing_route_and_method(self):
        for response, code, message in (
            (self.client.get("/api/no-such-route/"), 404, "请求的资源不存在。"),
            (self.client.post("/api/health/"), 405, "该接口不支持此请求方法。"),
        ):
            self.assertEqual(response.status_code, code)
            self.assertEqual(response.json(), {
                "code": code, "message": "请求失败", "data": None,
                "errors": {"detail": message},
            })

    def test_unexpected_error_hides_internal_details(self):
        with self.assertLogs("core.exceptions", level="ERROR"):
            with patch("core.views.HealthView.get", side_effect=RuntimeError("内部错误信息")):
                response = self.client.get("/api/health/")
        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.json(), {
            "code": 500, "message": "请求失败", "data": None, "errors": None,
        })

    def test_frontend_cors(self):
        for origin in ("http://localhost:5173", "http://127.0.0.1:5173"):
            response = self.client.get("/api/health/", HTTP_ORIGIN=origin)
            self.assertEqual(response["Access-Control-Allow-Origin"], origin)
        response = self.client.get("/api/health/", HTTP_ORIGIN="http://example.invalid")
        self.assertNotIn("Access-Control-Allow-Origin", response)
