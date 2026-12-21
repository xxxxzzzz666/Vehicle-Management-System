from datetime import timedelta

from django.db import connection
from django.utils import timezone

from accounts.models import SysUser
from applications.models import UseApplication
from maintenance.models import Insurance, Maintenance
from violations.models import Violation


def seed_reminder_samples():
    if connection.vendor != "sqlite" or connection.settings_dict["NAME"] != ":memory:":
        raise RuntimeError("提醒样例仅允许使用内存库。")
    driver = SysUser.objects.select_related("driver").get(username="driver_demo").driver
    now = timezone.now()
    today = timezone.localdate(now)
    Insurance.objects.create(
        vehicle_id=2, company="模拟保险公司", policy_no="DEMO-REMINDER",
        start_date=today-timedelta(days=30), end_date=today+timedelta(days=10), premium="1200.00",
    )
    Maintenance.objects.create(
        vehicle_id=3, maintenance_type="例行保养", maintenance_date=today-timedelta(days=20),
        mileage_at_service="42000.0", next_service_mileage="48000.0",
    )
    Violation.objects.create(
        vehicle_id=1, driver=driver, violation_type="模拟违章待处理",
        violation_time=now-timedelta(days=1), fine_amount="100.00",
    )
    UseApplication.objects.create(
        driver=driver, department_id=driver.department_id, vehicle_id=3,
        purpose="待审批提醒验收", plan_start=now+timedelta(days=2),
        plan_end=now+timedelta(days=2, hours=1),
    )
