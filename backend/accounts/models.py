"""部门及车辆系统账号。暂不替换 Django 自带的认证模型。"""

from django.core.exceptions import ValidationError
from django.db import models


class SysUser(models.Model):
    class Role(models.TextChoices):
        ADMIN = "管理员", "管理员"
        APPROVER = "部门审批人员", "部门审批人员"
        DRIVER = "驾驶员", "驾驶员"

    id = models.AutoField("用户编号", db_column="UserID", primary_key=True)
    driver = models.OneToOneField(
        "drivers.Driver",
        on_delete=models.PROTECT,
        db_column="DriverID",
        related_name="account",
        verbose_name="驾驶员档案",
        blank=True,
        null=True,
    )
    username = models.CharField("用户名", db_column="UserName", max_length=50, unique=True)
    password_hash = models.CharField(
        "密码摘要", db_column="PasswordHash", max_length=255, editable=False
    )
    role = models.CharField(
        "角色", db_column="Role", max_length=20, choices=Role.choices, default=Role.DRIVER
    )

    class Meta:
        managed = False
        db_table = "sysuser"
        verbose_name = "系统用户"
        verbose_name_plural = verbose_name

    def clean(self):
        super().clean()
        if self.role == self.Role.DRIVER and self.driver_id is None:
            raise ValidationError({"driver": "驾驶员账号必须绑定驾驶员档案。"})
        if self.role in (self.Role.ADMIN, self.Role.APPROVER) and self.driver_id is not None:
            raise ValidationError({"driver": "管理员和部门审批人员不能绑定驾驶员档案。"})

    def __str__(self):
        return self.username


class Department(models.Model):
    id = models.AutoField("部门编号", db_column="DepartmentID", primary_key=True)
    name = models.CharField("部门名称", db_column="DepartmentName", max_length=100, unique=True)
    manager = models.CharField("负责人", db_column="Manager", max_length=50, blank=True, null=True)
    phone = models.CharField(
        "部门电话", db_column="DepartmentPhone", max_length=20, blank=True, null=True
    )
    # 只限制当前部门审批人的候选账号，不能据此过滤历史审批记录。
    approver = models.ForeignKey(
        "accounts.SysUser",
        on_delete=models.PROTECT,
        db_column="ApproverUserID",
        related_name="assigned_departments",
        verbose_name="当前审批人",
        limit_choices_to={"role": SysUser.Role.APPROVER},
        blank=True,
        null=True,
    )

    class Meta:
        managed = False
        db_table = "department"
        verbose_name = "部门"
        verbose_name_plural = verbose_name

    def __str__(self):
        return self.name


class AccountAccess(models.Model):
    account = models.OneToOneField(
        SysUser, primary_key=True, on_delete=models.CASCADE, related_name="access_state",
    )
    enabled = models.BooleanField(default=True)
    revision = models.PositiveIntegerField(default=0)


class AccountProfile(models.Model):
    account = models.OneToOneField(SysUser, primary_key=True, on_delete=models.CASCADE, related_name="profile")
    name = models.CharField(max_length=50, blank=True, default="")
    gender = models.CharField(max_length=10, blank=True, default="")
    phone = models.CharField(max_length=20, blank=True, default="")
    email = models.EmailField(blank=True, default="")
