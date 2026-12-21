"""管理员维护资料时的关系约束和权限回归测试。"""
from unittest import skipUnless

from django.apps import apps
from django.contrib.auth.hashers import check_password
from django.db import connection
from django.test import TestCase
from rest_framework.test import APIClient

from accounts.authentication import AccountIdentity
from accounts.models import Department, SysUser
from drivers.models import Driver


MEMORY = connection.vendor == "sqlite" and connection.is_in_memory_db()


@skipUnless(MEMORY, "使用 demo.settings 运行")
class DirectoryTests(TestCase):
    databases = {"default"} if MEMORY else set()
    base = "/api/manage/"

    @classmethod
    def setUpClass(cls):
        cls.tables = [model for model in apps.get_models() if not model._meta.managed]
        with connection.schema_editor() as editor:
            for model in cls.tables:
                editor.create_model(model)
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        with connection.schema_editor() as editor:
            for model in reversed(cls.tables):
                editor.delete_model(model)

    def setUp(self):
        self.client = APIClient()
        self.admin = SysUser.objects.create(username="unit_admin", role=SysUser.Role.ADMIN)
        self.reviewer = SysUser.objects.create(username="unit_review", role=SysUser.Role.APPROVER)
        self.client.force_authenticate(user=AccountIdentity.from_user(self.admin))

    def call(self, method, path, status, values=None):
        response = getattr(self.client, method)(self.base + path, values or {}, format="json")
        self.assertEqual(response.status_code, status, response.content[:400])
        if status != 204:
            return response.json()

    def test_lifecycle(self):
        dept = self.call("post", "departments/", 201, {"name":"甲部", "approver":self.reviewer.id})["data"]
        driver = self.call("post", "drivers/", 201, {
            "name":"王师傅", "department":dept["id"], "license_no":"UNIT-11",
        })["data"]
        fields = {"username":"unit_driver", "role":"驾驶员", "driver":driver["id"], "password":"Fleet-unit17"}
        user = self.call("post", "accounts/", 201, fields)["data"]
        self.assertNotIn("password", user)
        self.assertNotIn("password_hash", user)
        upath = f"accounts/{user['id']}/"
        dpath = f"drivers/{driver['id']}/"
        deptpath = f"departments/{dept['id']}/"
        self.call("patch", upath, 200, {"username":"unit_renamed"})
        account = SysUser.objects.get(pk=user["id"])
        self.assertTrue(check_password(fields["password"], account.password_hash))
        self.call("patch", upath, 200, {"password":"Fleet-unit18"})
        account.refresh_from_db()
        self.assertTrue(check_password("Fleet-unit18", account.password_hash))
        self.call("patch", dpath, 200, {"license_type":"C1"})
        self.call("patch", deptpath, 200, {"name":"乙部"})
        self.assertEqual(self.call("get", "drivers/?search=乙部", 200)["data"]["count"], 1)
        self.call("delete", deptpath, 409)
        self.call("delete", dpath, 409)
        self.call("delete", upath, 204)
        self.call("delete", dpath, 204)
        self.call("delete", deptpath, 204)

    def test_role_checks(self):
        for identity in (None, AccountIdentity.from_user(self.reviewer),
                         AccountIdentity(999, "unit_driver", "驾驶员", 999)):
            self.client.force_authenticate(user=identity)
            for path in ("accounts/", "drivers/", "departments/"):
                for method, endpoint in (("get", path), ("post", path),
                                         ("patch", path+"1/"), ("delete", path+"1/")):
                    with self.subTest(role=identity, path=endpoint, method=method):
                        self.call(method, endpoint, 403)

    def test_block_invalid_relations(self):
        self.call("post", "departments/", 400, {"name":"甲部", "approver":self.admin.id})
        dept = Department.objects.create(name="甲部", approver=self.reviewer)
        self.call("post", "departments/", 400, {"name":"甲部"})
        self.call("patch", f"accounts/{self.reviewer.id}/", 400, {"role":"管理员"})
        self.call("post", "drivers/", 400, {"name":"甲", "license_no":"A", "department":999})
        self.call("post", "accounts/", 400, {
            "username":"new", "role":"驾驶员", "password":"Test-sample19"
        })
        driver = Driver.objects.create(name="甲", license_no="A", department=dept)
        fields = {"username":"new", "password":"Test-sample19","role":"管理员","driver":driver.pk}
        self.call("post", "accounts/", 400, fields)
        fields["role"] = "驾驶员"
        self.call("post", "accounts/", 201, fields)
        fields["username"] = "other"
        self.call("post", "accounts/", 400, fields)
        self.assertFalse(SysUser.objects.filter(username="other").exists())

    def test_preserve_current_administrator(self):
        self.call("delete", f"accounts/{self.admin.pk}/", 400)
        self.call("patch", f"accounts/{self.admin.pk}/", 400, {"role":"部门审批人员"})
        self.assertTrue(SysUser.objects.filter(pk=self.admin.pk, role="管理员").exists())
