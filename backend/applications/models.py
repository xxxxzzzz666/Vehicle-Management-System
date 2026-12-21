"""申请人与实际审批人分别关联驾驶员档案和系统用户。"""

from datetime import datetime

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.functions import Now
from django.utils.timezone import is_aware


class UseApplication(models.Model):
    class Status(models.TextChoices):
        PENDING = "待审批", "待审批"
        APPROVED = "已通过", "已通过"
        REJECTED = "已拒绝", "已拒绝"
        CANCELLED = "已取消", "已取消"

    id = models.AutoField("申请编号", db_column="ApplicationID", primary_key=True)
    driver = models.ForeignKey(
        "drivers.Driver",
        on_delete=models.PROTECT,
        db_column="DriverID",
        related_name="applications",
        verbose_name="申请驾驶员",
    )
    # 历史审批人可为管理员。部门换人不能改变已经作出的审批决定。
    reviewer = models.ForeignKey(
        "accounts.SysUser",
        on_delete=models.PROTECT,
        db_column="UserID",
        related_name="reviewed_applications",
        verbose_name="实际审批人",
        blank=True,
        null=True,
    )
    department = models.ForeignKey(
        "accounts.Department",
        on_delete=models.PROTECT,
        db_column="DepartmentID",
        related_name="applications",
        verbose_name="申请部门",
    )
    vehicle = models.ForeignKey(
        "vehicles.Vehicle",
        on_delete=models.PROTECT,
        db_column="VehicleID",
        related_name="applications",
        verbose_name="申请车辆",
    )
    purpose = models.CharField("用车事由", db_column="Purpose", max_length=255)
    destination = models.CharField(
        "目的地", db_column="Destination", max_length=255, blank=True, null=True
    )
    plan_start = models.DateTimeField("计划出车时间", db_column="PlanStart")
    plan_end = models.DateTimeField("计划归还时间", db_column="PlanEnd")
    apply_status = models.CharField(
        "申请状态", db_column="ApplyStatus", max_length=20,
        choices=Status.choices, default=Status.PENDING,
    )
    apply_time = models.DateTimeField(
        "申请时间", db_column="ApplyTime", db_default=Now(), editable=False
    )
    approval_time = models.DateTimeField(
        "审批时间", db_column="ApprovalTime", blank=True, null=True
    )
    approval_comment = models.CharField(
        "审批意见", db_column="ApprovalComment", max_length=500, blank=True, null=True
    )

    class Meta:
        managed = False
        db_table = "useapplication"
        verbose_name = "用车申请"
        verbose_name_plural = verbose_name

    def clean(self):
        super().clean()
        start, end = self.plan_start, self.plan_end
        if isinstance(start, datetime) and isinstance(end, datetime):
            if is_aware(start) != is_aware(end):
                raise ValidationError({"plan_end": "计划起止时间的时区格式应一致。"})
            if end <= start:
                raise ValidationError({"plan_end": "计划归还时间必须晚于计划出车时间。"})

    def __str__(self):
        return f"用车申请 {self.pk}（{self.apply_status}）"


class Cancellation(models.Model):
    class Status(models.TextChoices):
        PENDING = "待确认", "待确认"
        CONFIRMED = "已确认", "已确认"
        REJECTED = "已拒绝", "已拒绝"

    application = models.ForeignKey(
        UseApplication, on_delete=models.PROTECT, related_name="cancellations"
    )
    reason = models.CharField(max_length=500)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    requested_at = models.DateTimeField(auto_now_add=True)
    # 记录业务账号编号，保持原审批字段和原账号表结构。
    reviewer = models.PositiveIntegerField(null=True)
    resolved_at = models.DateTimeField(null=True)
    comment = models.CharField(max_length=500, blank=True, default="")
