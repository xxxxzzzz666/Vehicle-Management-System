"""违章记录可暂未关联驾驶员。"""

from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models


class Violation(models.Model):
    class Status(models.TextChoices):
        PENDING = "未处理", "未处理"
        PROCESSING = "处理中", "处理中"
        RESOLVED = "已处理", "已处理"

    id = models.AutoField("违章编号", db_column="ViolationID", primary_key=True)
    driver = models.ForeignKey(
        "drivers.Driver",
        on_delete=models.PROTECT,
        db_column="DriverID",
        related_name="violations",
        verbose_name="驾驶员",
        blank=True,
        null=True,
    )
    vehicle = models.ForeignKey(
        "vehicles.Vehicle",
        on_delete=models.PROTECT,
        db_column="VehicleID",
        related_name="violations",
        verbose_name="车辆",
    )
    violation_time = models.DateTimeField("违章时间", db_column="ViolationTime")
    location = models.CharField(
        "违章地点", db_column="Location", max_length=255, blank=True, null=True
    )
    fine_amount = models.DecimalField(
        "罚款金额", db_column="FineAmount", max_digits=10, decimal_places=2,
        default=Decimal("0.00"), validators=[MinValueValidator(0)],
    )
    handle_status = models.CharField(
        "处理状态", db_column="HandleStatus", max_length=20,
        choices=Status.choices, default=Status.PENDING,
    )
    handle_date = models.DateField("处理日期", db_column="HandleDate", blank=True, null=True)
    violation_type = models.CharField(
        "违章类型", db_column="ViolationType", max_length=100, blank=True, null=True
    )

    class Meta:
        managed = False
        db_table = "violation"
        verbose_name = "违章记录"
        verbose_name_plural = verbose_name

    def __str__(self):
        return f"违章记录 {self.pk}（{self.handle_status}）"
