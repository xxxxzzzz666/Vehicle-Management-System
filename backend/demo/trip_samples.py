"""本机内存库使用与现有 MySQL 业务规则对应的出车和归还触发器。"""

from datetime import timedelta

from django.db import connection
from django.utils import timezone

from accounts.models import SysUser
from applications.models import UseApplication


def seed_trip_sample():
    if connection.vendor != "sqlite" or connection.settings_dict["NAME"] != ":memory:":
        raise RuntimeError("出车样例仅允许使用内存库。")
    with connection.cursor() as cursor:
        cursor.execute("""
            CREATE TRIGGER demo_depart AFTER INSERT ON vehicleuse
            WHEN NEW.ActualEnd IS NULL
            BEGIN
                UPDATE vehicle SET Status = '使用中' WHERE VehicleID = NEW.VehicleID;
            END
        """)
        cursor.execute("""
            CREATE TRIGGER demo_return AFTER UPDATE OF ActualEnd ON vehicleuse
            WHEN OLD.ActualEnd IS NULL AND NEW.ActualEnd IS NOT NULL
            BEGIN
                UPDATE vehicle
                SET Status = CASE WHEN Status = '使用中' THEN '空闲' ELSE Status END,
                    CurrentMileage = MAX(CurrentMileage, NEW.EndMileage)
                WHERE VehicleID = NEW.VehicleID;
            END
        """)
    account = SysUser.objects.select_related("driver").get(username="driver_demo")
    now = timezone.now()
    UseApplication.objects.create(
        driver=account.driver, department_id=account.driver.department_id,
        reviewer=SysUser.objects.get(username="review_demo"), vehicle_id=1,
        purpose="出车与归还验收", plan_start=now-timedelta(minutes=15),
        plan_end=now+timedelta(hours=10), apply_status=UseApplication.Status.APPROVED,
        approval_time=now-timedelta(minutes=20), approval_comment="同意安排",
    )

    from trips.models import VehicleUse

    for vehicle_id, days, mileage in ((1, 3, "12500.0"), (1, 2, "12680.5"), (3, 1, "48212.3")):
        started = now - timedelta(days=days)
        VehicleUse.objects.create(
            driver=account.driver, vehicle_id=vehicle_id,
            actual_start=started, actual_end=started + timedelta(hours=1),
            start_mileage=mileage, end_mileage=mileage, use_remark="历史验收样例",
        )
