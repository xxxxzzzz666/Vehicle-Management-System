"""第 07 阶段。通过正式路由登录，全程使用一次性的 SQLite 内存库。"""

from unittest import skipUnless

from django.contrib.auth.hashers import make_password
from django.core.cache import cache
from django.db import connection
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from drivers.models import Driver
from vehicles.models import Vehicle
from .models import Department, SysUser


IN_MEMORY = connection.vendor == "sqlite" and connection.is_in_memory_db()


@skipUnless(IN_MEMORY, "请使用 --settings=demo.settings 在内存库测试。")
class AccountAPITests(TestCase):
    databases = {"default"} if IN_MEMORY else set()
    models = (Department, Driver, SysUser, Vehicle)
    username_by_role = {
        SysUser.Role.ADMIN: "test_manager",
        SysUser.Role.APPROVER: "test_reviewer",
        SysUser.Role.DRIVER: "test_driver",
    }
    pages = {
        SysUser.Role.ADMIN: "/api/accounts/",
        SysUser.Role.APPROVER: "/api/accounts/my-departments/",
        SysUser.Role.DRIVER: "/api/accounts/my-driver/",
    }
    password = " sample only 07 "

    @classmethod
    def setUpClass(cls):
        if connection.vendor != "sqlite" or not connection.is_in_memory_db():
            raise RuntimeError("仅支持内存库。")
        with connection.schema_editor() as editor:
            for model in cls.models:
                editor.create_model(model)
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        with connection.schema_editor() as editor:
            for model in reversed(cls.models):
                editor.delete_model(model)

    @classmethod
    def setUpTestData(cls):
        first = Department.objects.create(name="甲部")
        other = Department.objects.create(name="乙部")
        cls.driver = Driver.objects.create(
            department=first, name="甲驾驶员", license_no="TEST01", phone="模拟电话"
        )
        Driver.objects.create(department=other, name="乙驾驶员", license_no="TEST02")
        Vehicle.objects.create(plate_no="测试-A01")
        for role, username in cls.username_by_role.items():
            user = SysUser.objects.create(
                username=username, password_hash=make_password(cls.password), role=role,
                driver=cls.driver if role == SysUser.Role.DRIVER else None,
            )
            if role == SysUser.Role.APPROVER:
                first.approver = user
                first.save(update_fields=["approver"])

    def setUp(self):
        self.client = APIClient(enforce_csrf_checks=True)
        self.addCleanup(cache.clear)

    def check(self, response, status=200):
        self.assertEqual(response.status_code, status, response.content[:300])
        body = response.json()
        self.assertEqual(body["code"], status)
        if status == 200:
            self.assertNotIn("password", str(body).lower())
            self.assertIsNone(body["errors"])
            return body["data"]
        self.assertIsNone(body["data"])
        return body["errors"]

    def token(self):
        return self.check(self.client.get("/api/auth/csrf/"))["csrf_token"]

    def login(self, role):
        result = self.check(self.client.post(
            "/api/auth/login/",
            {"username": self.username_by_role[role], "password": self.password},
            format="json", HTTP_X_CSRFTOKEN=self.token(),
        ))
        self.assertEqual(result["user"]["role"], role)
        self.assertEqual(self.check(self.client.get("/api/auth/me/")), result["user"])
        return result["csrf_token"]

    def test_anonymous(self):
        for url in ("/api/vehicles/", "/api/auth/me/", *self.pages.values()):
            self.check(self.client.get(url), 403)
        self.check(self.client.get("/api/auth/login/"), 405)

    def test_input_errors(self):
        def submit(username, password):
            return self.check(self.client.post(
                "/api/auth/login/", {"username": username, "password": password},
                format="json", HTTP_X_CSRFTOKEN=self.token(),
            ), 400)
        self.assertIn("username", submit("", self.password))
        self.assertIn("password", submit("test_driver", ""))
        self.assertEqual(submit("test_driver", "incorrect"), submit("absent", self.password))
        self.check(self.client.get("/api/auth/me/"), 403)

    def check_logout_and_csrf(self):
        self.check(self.client.post("/api/auth/login/", {}, format="json"), 403)
        token = self.login(SysUser.Role.ADMIN)
        self.check(self.client.post("/api/auth/logout/"), 403)
        self.check(self.client.get("/api/auth/me/"))
        self.check(self.client.post("/api/auth/logout/", HTTP_X_CSRFTOKEN=token))
        for path in ("/api/auth/me/", "/api/accounts/", "/api/vehicles/"):
            self.check(self.client.get(path), 403)

    def test_logout_and_csrf(self):
        self.check_logout_and_csrf()

    @override_settings(SESSION_ENGINE="django.contrib.sessions.backends.db")
    def test_django_db_sessions_in_memory(self):
        self.check_logout_and_csrf()

    def test_role_matrix_and_switch(self):
        for role in self.pages:
            self.login(role)
            for required, url in self.pages.items():
                with self.subTest(role=role, url=url):
                    self.check(self.client.get(url), 200 if required == role else 403)
            self.assertEqual(self.check(self.client.get("/api/vehicles/"))["count"], 1)
            self.check(self.client.get("/api/vehicles/1/"))

    def test_admin_list_is_read_only(self):
        self.login(SysUser.Role.ADMIN)
        result = self.check(self.client.get("/api/accounts/", {"search": "审批"}))
        self.assertEqual(result["count"], 1)
        self.assertEqual(set(result["results"][0]), {"id", "username", "role", "driver_id"})
        self.check(self.client.post(
            "/api/accounts/", {}, format="json", HTTP_X_CSRFTOKEN=self.token()
        ), 405)

    def test_assigned_departments_follow_current_assignment(self):
        self.login(SysUser.Role.APPROVER)
        url = self.pages[SysUser.Role.APPROVER]
        rows = self.check(self.client.get(url))
        self.assertEqual([d["name"] for d in rows], ["甲部"])
        Department.objects.update(approver=None)
        self.assertEqual(self.check(self.client.get(url)), [])

    def test_driver_scope(self):
        self.login(SysUser.Role.DRIVER)
        data = self.check(self.client.get(self.pages[SysUser.Role.DRIVER]))
        self.assertEqual(data, {
            "id": self.driver.pk, "name": "甲驾驶员", "department": "甲部", "license_type": None,
        })

    def test_role_change_requires_new_login(self):
        self.login(SysUser.Role.ADMIN)
        SysUser.objects.filter(role=SysUser.Role.ADMIN).update(role=SysUser.Role.APPROVER)
        self.check(self.client.get("/api/auth/me/"), 403)
        self.check(self.client.get("/api/accounts/"), 403)

    def test_password_change_requires_new_login(self):
        self.login(SysUser.Role.DRIVER)
        SysUser.objects.filter(role=SysUser.Role.DRIVER).update(password_hash=make_password(None))
        self.check(self.client.get("/api/vehicles/"), 403)

    def test_incomplete_driver_account(self):
        SysUser.objects.filter(role=SysUser.Role.DRIVER).update(driver=None)
        self.check(self.client.post(
            "/api/auth/login/", {"username": "test_driver", "password": self.password},
            format="json", HTTP_X_CSRFTOKEN=self.token(),
        ), 400)

    def test_own_profile_for_each_role(self):
        self.check(self.client.get("/api/auth/profile/"), 403)
        for role in self.username_by_role:
            with self.subTest(role=role):
                self.client = APIClient(enforce_csrf_checks=True)
                self.login(role)
                profile = self.check(self.client.get("/api/auth/profile/"))
                self.assertEqual(profile["username"], self.username_by_role[role])
                self.assertEqual(profile["phone"], "模拟电话" if role == SysUser.Role.DRIVER else None)
                self.assertEqual(profile["departments"], [] if role == SysUser.Role.ADMIN else ["甲部"])
                self.assertNotIn("license_no", profile)

    def test_change_password_keeps_current_session_and_invalidates_other_session(self):
        role = SysUser.Role.DRIVER
        other = self.client
        self.login(role)
        self.client = APIClient(enforce_csrf_checks=True)
        token = self.login(role)
        url = "/api/auth/change-password/"
        payload = {"current_password": self.password, "new_password": "New!sample-71-forest"}
        self.check(self.client.post(url, payload, format="json"), 403)
        self.check(self.client.post(
            url, {**payload, "current_password": "wrong"}, format="json", HTTP_X_CSRFTOKEN=token,
        ), 400)
        self.check(self.client.post(
            url, {**payload, "new_password": "123"}, format="json", HTTP_X_CSRFTOKEN=token,
        ), 400)
        self.check(self.client.post(url, payload, format="json", HTTP_X_CSRFTOKEN=token))
        self.check(self.client.get("/api/auth/me/"))
        self.check(other.get("/api/auth/me/"), 403)
        self.client = APIClient(enforce_csrf_checks=True)
        for password, status in ((self.password, 400), (payload["new_password"], 200)):
            self.check(self.client.post(
                "/api/auth/login/", {"username": self.username_by_role[role], "password": password},
                format="json", HTTP_X_CSRFTOKEN=self.token(),
            ), status)
