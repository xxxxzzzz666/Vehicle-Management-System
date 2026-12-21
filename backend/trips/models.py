"""实际出车与归还。状态及里程由数据库触发器更新，不在 save 中重复处理。"""

from datetime import datetime
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.utils.timezone import is_aware


class VehicleUse(models.Model):
    id = models.AutoField("使用记录编号", db_column="UseID", primary_key=True)
    driver = models.ForeignKey(
        "drivers.Driver",
        on_delete=models.PROTECT,
        db_column="DriverID",
        related_name="trips",
        verbose_name="驾驶员",
    )
    application = models.ForeignKey(
        "applications.UseApplication",
        on_delete=models.PROTECT,
        db_column="ApplicationID",
        related_name="trips",
        verbose_name="用车申请",
        blank=True,
        null=True,
    )
    vehicle = models.ForeignKey(
        "vehicles.Vehicle",
        on_delete=models.PROTECT,
        db_column="VehicleID",
        related_name="trips",
        verbose_name="车辆",
    )
    actual_start = models.DateTimeField("出车时间", db_column="ActualStart")
    actual_end = models.DateTimeField("归还时间", db_column="ActualEnd", blank=True, null=True)
    start_mileage = models.DecimalField(
        "出车里程", db_column="StartMileage", max_digits=10, decimal_places=1,
        validators=[MinValueValidator(0)],
    )
    end_mileage = models.DecimalField(
        "归还里程", db_column="EndMileage", max_digits=10, decimal_places=1,
        validators=[MinValueValidator(0)], blank=True, null=True,
    )
    use_remark = models.CharField(
        "用车备注", db_column="UseRemark", max_length=500, blank=True, null=True
    )

    class Meta:
        managed = False
        db_table = "vehicleuse"
        verbose_name = "车辆使用记录"
        verbose_name_plural = verbose_name

    def clean(self):
        super().clean()
        errors = {}
        start, end = self.actual_start, self.actual_end
        if isinstance(start, datetime) and isinstance(end, datetime):
            if is_aware(start) != is_aware(end):
                errors["actual_end"] = "出车和归还时间的时区格式应一致。"
            elif end < start:
                errors["actual_end"] = "归还时间不能早于出车时间。"

        # full_clean() 已将通过字段校验的里程转成 Decimal。
        before, after = self.start_mileage, self.end_mileage
        if isinstance(before, (Decimal, int)) and isinstance(after, (Decimal, int)):
            if Decimal(before).is_finite() and Decimal(after).is_finite() and after < before:
                errors["end_mileage"] = "归还里程不能小于出车里程。"
        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return f"使用记录 {self.pk}（车辆 {self.vehicle_id}）"
