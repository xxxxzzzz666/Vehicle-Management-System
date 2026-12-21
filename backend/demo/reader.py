"""只在模拟库中创建三种可登录的只读账号。"""

import secrets

from django.contrib.auth.hashers import make_password
from django.db import connection


# 每次启动生成新演示口令，仅在本机验收页内使用。
DEMO_PASSWORD = secrets.token_urlsafe(12)


def seed_readers():
    from accounts.models import AccountAccess, AccountProfile, Department, SysUser
    from drivers.models import Driver

    if connection.vendor != "sqlite" or connection.settings_dict["NAME"] != ":memory:":
        raise RuntimeError("模拟账号只能在独立的内存库创建。")

    with connection.schema_editor() as editor:
        for model in (Department, Driver, SysUser, AccountAccess, AccountProfile):
            editor.create_model(model)
    dept = Department.objects.create(name="运营一部")
    Department.objects.create(name="综合保障部")
    driver = Driver.objects.create(
        name="陈小川", department=dept, license_no="DEMO-001", license_type="C1"
    )
    for name, role, binding in (
        ("admin_demo", SysUser.Role.ADMIN, None),
        ("review_demo", SysUser.Role.APPROVER, None),
        ("driver_demo", SysUser.Role.DRIVER, driver),
    ):
        user = SysUser.objects.create(
            username=name, role=role, driver=binding,
            password_hash=make_password(DEMO_PASSWORD),
        )
        if role == SysUser.Role.APPROVER:
            dept.approver = user
            dept.save(update_fields=["approver"])
