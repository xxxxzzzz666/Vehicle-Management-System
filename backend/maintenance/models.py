"""维修保养与保险记录分别关联车辆。"""

from datetime import date
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models


class Maintenance(models.Model):
    id = models.AutoField("维修编号", db_column="MaintenanceID", primary_key=True)
    vehicle = models.ForeignKey(
        "vehicles.Vehicle",
        on_delete=models.PROTECT,
        db_column="VehicleID",
        related_name="maintenance_records",
        verbose_name="车辆",
    )
    maintenance_type = models.CharField("维修类型", db_column="MaintenanceType", max_length=30)
    maintenance_date = models.DateField("维修日期", db_column="MaintenanceDate")
    description = models.CharField(
        "维修说明", db_column="Description", max_length=500, blank=True, null=True
    )
    vendor = models.CharField(
        "服务商", db_column="Vendor", max_length=100, blank=True, null=True
    )
    cost = models.DecimalField(
        "费用", db_column="Cost", max_digits=10, decimal_places=2,
        default=Decimal("0.00"), validators=[MinValueValidator(0)],
    )
    mileage_at_service = models.DecimalField(
        "维修时里程", db_column="MileageAtService", max_digits=10, decimal_places=1,
        validators=[MinValueValidator(0)], blank=True, null=True,
    )
    next_service_mileage = models.DecimalField(
        "下次保养里程", db_column="NextServiceMileage", max_digits=10, decimal_places=1,
        validators=[MinValueValidator(0)], blank=True, null=True,
    )

    class Meta:
        managed = False
        db_table = "maintenance"
        verbose_name = "维修保养"
        verbose_name_plural = verbose_name

    def __str__(self):
        return f"{self.maintenance_type}（{self.maintenance_date}）"


class Insurance(models.Model):
    id = models.AutoField("保险编号", db_column="InsuranceID", primary_key=True)
    vehicle = models.ForeignKey(
        "vehicles.Vehicle",
        on_delete=models.PROTECT,
        db_column="VehicleID",
        related_name="insurance_policies",
        verbose_name="车辆",
    )
    company = models.CharField("保险公司", db_column="Company", max_length=100)
    insurance_type = models.CharField(
        "保险类型", db_column="InsuranceType", max_length=50, blank=True, null=True
    )
    policy_no = models.CharField("保单号", db_column="PolicyNo", max_length=50, unique=True)
    start_date = models.DateField("保险开始日期", db_column="StartDate")
    end_date = models.DateField("保险结束日期", db_column="EndDate")
    premium = models.DecimalField(
        "保费", db_column="Premium", max_digits=10, decimal_places=2,
        validators=[MinValueValidator(0)],
    )

    class Meta:
        managed = False
        db_table = "insurance"
        verbose_name = "车辆保险"
        verbose_name_plural = verbose_name

    def clean(self):
        super().clean()
        if isinstance(self.start_date, date) and isinstance(self.end_date, date):
            if self.end_date < self.start_date:
                raise ValidationError({"end_date": "保险结束日期不能早于开始日期。"})

    def __str__(self):
        return self.policy_no
