"""车辆基本资料。出车和归还时由现有数据库触发器维护状态与里程。"""

from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models


class Vehicle(models.Model):
    class Status(models.TextChoices):
        IDLE = "空闲", "空闲"
        IN_USE = "使用中", "使用中"
        MAINTENANCE = "维修中", "维修中"
        DISABLED = "停用", "停用"

    id = models.AutoField("车辆编号", db_column="VehicleID", primary_key=True)
    plate_no = models.CharField("车牌号码", db_column="PlateNo", max_length=20, unique=True)
    brand = models.CharField("品牌", db_column="Brand", max_length=50, blank=True, null=True)
    model = models.CharField("型号", db_column="Model", max_length=50, blank=True, null=True)
    vehicle_type = models.CharField(
        "车辆类型", db_column="VehicleType", max_length=30, blank=True, null=True
    )
    purchase_date = models.DateField("购置日期", db_column="PurchaseDate", blank=True, null=True)
    seat_count = models.IntegerField(
        "座位数", db_column="SeatCount", validators=[MinValueValidator(1)], blank=True, null=True
    )
    current_mileage = models.DecimalField(
        "当前里程",
        db_column="CurrentMileage",
        max_digits=10,
        decimal_places=1,
        default=Decimal("0.0"),
        validators=[MinValueValidator(0)],
    )
    status = models.CharField(
        "车辆状态", db_column="Status", max_length=20, choices=Status.choices, default=Status.IDLE
    )

    class Meta:
        managed = False
        db_table = "vehicle"
        verbose_name = "车辆"
        verbose_name_plural = verbose_name

    @property
    def display_name(self):
        return " ".join(part.strip() for part in (self.brand, self.model) if part and part.strip())

    def __str__(self):
        return self.plate_no
