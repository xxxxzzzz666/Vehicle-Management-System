"""驾驶员档案与登录账号分别存储，档案可以暂未绑定账号。"""

from django.db import models


class Driver(models.Model):
    id = models.AutoField("驾驶员编号", db_column="DriverID", primary_key=True)
    department = models.ForeignKey(
        "accounts.Department",
        on_delete=models.PROTECT,
        db_column="DepartmentID",
        related_name="drivers",
        verbose_name="所属部门",
    )
    name = models.CharField("姓名", db_column="Name", max_length=50)
    gender = models.CharField("性别", db_column="Gender", max_length=10, blank=True, null=True)
    phone = models.CharField(
        "联系电话", db_column="DriverPhone", max_length=20, blank=True, null=True
    )
    license_no = models.CharField("驾驶证号", db_column="LicenseNo", max_length=30, unique=True)
    license_type = models.CharField(
        "准驾车型", db_column="LicenseType", max_length=20, blank=True, null=True
    )

    class Meta:
        managed = False
        db_table = "driver"
        verbose_name = "驾驶员"
        verbose_name_plural = verbose_name

    def __str__(self):
        return self.name
