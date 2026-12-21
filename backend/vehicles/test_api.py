"""车辆列表与详情接口验收。仅在独立的 SQLite 内存测试库中创建模拟表。"""

from datetime import date
from types import SimpleNamespace
from unittest import skipUnless
from urllib.parse import urlsplit

from django.db import connection
from django.test import TestCase
from rest_framework.test import APIClient

from .models import Vehicle


IN_MEMORY = connection.vendor == "sqlite" and connection.is_in_memory_db()


@skipUnless(IN_MEMORY, "请使用 --settings=demo.settings 在内存库测试。")
class VehicleAPITests(TestCase):
    # 发现测试时也不向 Django 申请创建或销毁任何 MySQL 测试库。
    databases = {"default"} if IN_MEMORY else set()
    client_class = APIClient
    url = "/api/vehicles/"
    fields = {
        "id", "plate_no", "brand", "model", "vehicle_type",
        "purchase_date", "seat_count", "current_mileage", "status",
    }

    @classmethod
    def setUpClass(cls):
        if connection.vendor != "sqlite" or not connection.is_in_memory_db():
            raise RuntimeError("车辆接口测试只允许使用 SQLite 内存库。")
        # managed=False 的表不会由迁移建立。建表、删表均在 TestCase 事务外执行。
        with connection.schema_editor() as editor:
            editor.create_model(Vehicle)
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        with connection.schema_editor() as editor:
            editor.delete_model(Vehicle)

    @classmethod
    def setUpTestData(cls):
        # 里程刻意包含相同数值，同时覆盖 99 与 1000 的数值排序。
        samples = [
            ("春风", "星云", "轿车", 5, 1000, "空闲"),
            ("春风", "蓝天", "商务车", 7, 99, "空闲"),
            ("秋雨", "星云", "轿车", 5, 1000, "使用中"),
            ("春风", "星河", "轿车", 5, 500, "空闲"),
            ("冬雪", "远山", "客车", 9, 500, "维修中"),
            ("秋雨", "蓝天", "商务车", 7, 0, "停用"),
        ]
        for pk, (brand, model, kind, seats, mileage, status) in enumerate(samples, 1):
            Vehicle.objects.create(
                id=pk, plate_no=f"模拟-A{pk:03}", brand=brand, model=model,
                vehicle_type=kind, purchase_date=date(2025, pk, 1), seat_count=seats,
                current_mileage=mileage, status=status,
            )

    def setUp(self):
        self.client.force_authenticate(user=SimpleNamespace(is_authenticated=True))

    def check_response(self, response, status=200):
        self.assertEqual(response.status_code, status)
        body = response.json()
        self.assertEqual(set(body), {"code", "message", "data", "errors"})
        self.assertEqual(body["code"], status)
        if status == 200:
            self.assertIsNone(body["errors"])
            return body["data"]
        self.assertIsNone(body["data"])
        self.assertTrue(body["errors"])
        return body["errors"]

    def get_page(self, **params):
        return self.check_response(self.client.get(self.url, params))

    def assert_ids(self, page, expected):
        self.assertEqual([row["id"] for row in page["results"]], expected)

    def test_anonymous_access_denied(self):
        anonymous = APIClient()
        for url in (self.url, self.url + "1/"):
            self.check_response(anonymous.get(url), 403)

    def test_list_and_detail(self):
        page = self.get_page()
        self.assertEqual(set(page), {"page", "page_size", "count", "total_pages",
                                     "next", "previous", "results"})
        self.assertEqual((page["page"], page["page_size"]), (1, 10))
        self.assertEqual((page["count"], page["total_pages"]), (6, 1))
        self.assertIsNone(page["next"])
        self.assertIsNone(page["previous"])
        self.assert_ids(page, [1, 2, 3, 4, 5, 6])
        detail = self.check_response(self.client.get(self.url + "1/"))
        self.assertEqual(set(detail), self.fields)
        self.assertEqual(detail, page["results"][0])
        self.assertEqual(detail["purchase_date"], "2025-01-01")
        self.assertEqual(detail["current_mileage"], "1000.0")

    def test_optional_vehicle_data(self):
        row = Vehicle.objects.create(plate_no="模拟-A007")
        detail = self.check_response(self.client.get(f"{self.url}{row.pk}/"))
        for key in ("brand", "model", "vehicle_type", "purchase_date", "seat_count"):
            self.assertIsNone(detail[key])
        self.assertEqual(detail["current_mileage"], "0.0")
        self.assertEqual(detail["status"], "空闲")

    def test_search_across_fields(self):
        for term, ids in [
            ("A002", [2]), ("秋雨", [3, 6]), ("星云", [1, 3]),
            ("商务", [2, 6]), ("春风 轿车", [1, 4]),
        ]:
            with self.subTest(term=term):
                self.assert_ids(self.get_page(search=term), ids)

    def test_filtered_pagination_links(self):
        first = self.get_page(search="星", status="空闲", ordering="current_mileage", page_size=1)
        self.assertEqual((first["count"], first["total_pages"]), (2, 2))
        self.assert_ids(first, [4])
        self.assertIsNone(first["previous"])
        # 沿接口实际返回的 URL 翻页，验证筛选、排序和每页条数均被保留。
        self.assertEqual(urlsplit(first["next"]).path, self.url)
        second = self.check_response(self.client.get(first["next"]))
        self.assertEqual(second["page"], 2)
        self.assert_ids(second, [1])
        self.assertIsNone(second["next"])
        back = self.check_response(self.client.get(second["previous"]))
        self.assert_ids(back, [4])

    def test_stable_sorting(self):
        self.assert_ids(self.get_page(ordering="-current_mileage"), [1, 3, 4, 5, 2, 6])
        self.assert_ids(self.get_page(ordering="seat_count,-id"), [4, 3, 1, 6, 2, 5])
        # 相同里程跨分页边界时不能漏车或重复。
        self.assert_ids(self.get_page(ordering="-current_mileage", page_size=1, page=2), [3])

    def test_empty_results_and_page_size_limit(self):
        page = self.get_page(search="无此车型", page_size=100)
        self.assertEqual((page["page"], page["page_size"]), (1, 100))
        self.assertEqual((page["count"], page["total_pages"]), (0, 0))
        self.assert_ids(page, [])
        self.assertIsNone(page["next"])
        self.assertIsNone(page["previous"])

    def test_invalid_parameters(self):
        for key, value in [
            ("page", 0), ("page", -1), ("page", "1.5"), ("page", 2),
            ("page_size", 0), ("page_size", -5), ("page_size", 101),
            ("status", "空"), ("search", "车" * 101), ("ordering", "id,-id"),
            ("ordering", "plate_no,unknown"), ("ordering", "driver__name"),
        ]:
            with self.subTest(key=key, value=value):
                errors = self.check_response(self.client.get(self.url, {key: value}), 400)
                self.assertIn(key, errors)

    def test_duplicate_parameters(self):
        for key, value in [("page", "1"), ("page_size", "5"), ("search", "春风"),
                           ("status", "空闲"), ("ordering", "id")]:
            with self.subTest(key=key):
                response = self.client.get(self.url, {key: [value, value]})
                self.assertIn(key, self.check_response(response, 400))

    def test_missing_vehicle_and_read_only_methods(self):
        self.check_response(self.client.get(self.url + "999/"), 404)
        self.check_response(self.client.post(self.url, {}, format="json"), 405)
        self.check_response(self.client.patch(self.url + "1/", {}, format="json"), 405)
        self.check_response(self.client.delete(self.url + "1/"), 405)
        self.assertEqual(Vehicle.objects.count(), 6)
