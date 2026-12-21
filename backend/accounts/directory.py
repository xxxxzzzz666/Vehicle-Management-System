"""管理员维护部门、驾驶员和业务账号。"""

from django.contrib.auth.hashers import make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.db.models import Prefetch, Q
from django.db.models.deletion import ProtectedError
from django.utils import timezone
from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.response import Response
from rest_framework.generics import get_object_or_404
from rest_framework.routers import SimpleRouter

from core.listing import KeywordSearch, ListPagination, StableOrdering
from drivers.models import Driver
from maintenance.models import Insurance, Maintenance
from trips.models import VehicleUse
from vehicles.models import Vehicle
from violations.api import ViolationForm
from violations.models import Violation
from .authentication import AccountSessionAuthentication, account_enabled
from .insurance_coverage import NOTICE_DAYS, current_coverage
from .models import AccountAccess, Department, SysUser
from .permissions import IsAdministrator


class DepartmentForm(serializers.ModelSerializer):
    approver_name = serializers.CharField(source='approver.username', read_only=True, default=None)
    approver = serializers.PrimaryKeyRelatedField(
        queryset=SysUser.objects.filter(role=SysUser.Role.APPROVER),
        required=False, allow_null=True,
    )

    class Meta:
        model = Department
        fields = ("id", "name", "manager", "phone", "approver", "approver_name")

    def validate_approver(self, user):
        if user and not SysUser.objects.select_for_update().filter(
            pk=user.pk, role=SysUser.Role.APPROVER, driver__isnull=True
        ).exists():
            raise ValidationError("请选择有效的部门审批人员。")
        return user


class DriverForm(serializers.ModelSerializer):
    department_name = serializers.CharField(source='department.name', read_only=True)
    class Meta:
        model = Driver
        fields = ("id", "department", "name", "gender", "phone", "license_no", "license_type", "department_name")


class AccountAccessForm(serializers.Serializer):
    enabled = serializers.BooleanField()


class AccountForm(serializers.ModelSerializer):
    enabled = serializers.SerializerMethodField()

    def get_enabled(self, user):
        return account_enabled(user)

    driver_name = serializers.CharField(source='driver.name', read_only=True, default=None)
    password = serializers.CharField(
        write_only=True, trim_whitespace=False, max_length=256, min_length=8, required=False
    )

    class Meta:
        model = SysUser
        fields = ("id", "username", "role", "driver", "password", "driver_name", "enabled")
        extra_kwargs = {"role": {"required": True}}

    def validate(self, attrs):
        user = self.instance
        role = attrs.get("role", getattr(user, "role", None))
        driver = attrs.get("driver", getattr(user, "driver_id", None))
        if (role == SysUser.Role.DRIVER) != bool(driver):
            raise ValidationError({"driver": "驾驶员账号必须绑定档案，其他角色须留空。"})
        if user and role != user.role:
            if user.pk == self.context["request"].user.id:
                raise ValidationError({"role": "当前登录管理员不能更改自己的角色。"})
            if user.assigned_departments.exists():
                raise ValidationError({"role": "请先交接该账号负责的部门。"})
        if "password" in attrs:
            password = attrs.pop("password")
            try:
                validate_password(password)
            except DjangoValidationError as exc:
                raise ValidationError({"password": exc.messages}) from exc
            attrs["password_hash"] = make_password(password)
        elif not user:
            raise ValidationError({"password": "创建账号时需要设置密码。"})
        return attrs


class DirectoryConflict(APIException):
    status_code = 409
    default_detail = "资料存在重复或关联冲突，请刷新后检查。"


class DirectoryViewSet(viewsets.ModelViewSet):
    authentication_classes = (AccountSessionAuthentication,)
    permission_classes = (IsAdministrator,)
    pagination_class = ListPagination
    filter_backends = (KeywordSearch, StableOrdering)
    ordering = ("id",)
    related_field = None
    http_method_names = ("get", "post", "patch", "delete", "head", "options")

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.action in ("partial_update", "destroy"):
            return queryset.select_for_update()
        related = self.related_field
        if isinstance(related, str):
            related = (related,)
        return queryset.select_related(*related) if related else queryset

    def filter_queryset(self, queryset):
        return super().filter_queryset(queryset) if self.action == "list" else queryset

    def dispatch(self, request, *args, **kwargs):
        if request.method in ("POST", "PATCH", "DELETE"):
            with transaction.atomic():
                return super().dispatch(request, *args, **kwargs)
        return super().dispatch(request, *args, **kwargs)

    def handle_exception(self, exc):
        if self.request.method in ("POST", "PATCH", "DELETE"):
            transaction.set_rollback(True)
        if isinstance(exc, IntegrityError) and not isinstance(exc, ProtectedError):
            exc = DirectoryConflict()
        return super().handle_exception(exc)


class DepartmentViewSet(DirectoryViewSet):
    related_field = "approver"
    queryset = Department.objects.all()
    serializer_class = DepartmentForm
    search_fields = ("name", "manager", "phone")
    ordering_fields = ("id", "name")


class DriverViewSet(DirectoryViewSet):
    related_field = "department"
    queryset = Driver.objects.all()
    serializer_class = DriverForm
    search_fields = ("name", "phone", "license_no", "department__name")
    ordering_fields = ("id", "name")


class AccountViewSet(DirectoryViewSet):
    related_field = ("driver", "access_state")
    queryset = SysUser.objects.defer("password_hash")
    serializer_class = AccountForm
    search_fields = ("username", "role")
    ordering_fields = ("id", "username")

    @action(detail=True, methods=["patch"])
    def access(self, request, pk=None):
        user = get_object_or_404(SysUser.objects.select_for_update(), pk=pk)
        form = AccountAccessForm(data=request.data)
        form.is_valid(raise_exception=True)
        enabled = form.validated_data["enabled"]
        if not enabled and user.pk == request.user.id:
            raise ValidationError({"enabled": "当前登录管理员不能停用自己的账号。"})
        access, _ = AccountAccess.objects.get_or_create(account=user)
        if access.enabled != enabled:
            access.enabled = enabled
            access.revision += 1
            access.save(update_fields=["enabled", "revision"])
        return Response({"enabled": access.enabled})

    def perform_destroy(self, instance):
        if instance.pk == self.request.user.id:
            raise ValidationError({"detail": "当前登录管理员不能删除自己的账号。"})
        super().perform_destroy(instance)


class PlateNumberField(serializers.CharField):
    def to_internal_value(self, data):
        return super().to_internal_value(data).upper()


class VehicleForm(serializers.ModelSerializer):
    def build_standard_field(self, field_name, model_field):
        field_class, options = super().build_standard_field(field_name, model_field)
        return (PlateNumberField if field_name == "plate_no" else field_class), options

    class Meta:
        model = Vehicle
        fields = (
            "id", "plate_no", "brand", "model", "vehicle_type", "purchase_date",
            "seat_count", "current_mileage", "status",
        )

    def validate(self, attrs):
        vehicle = self.instance
        requested = attrs.get("status")
        if "current_mileage" in attrs and vehicle:
            if attrs["current_mileage"] != vehicle.current_mileage:
                raise ValidationError({"current_mileage": "车辆建档后的里程由归还登记更新。"})
        if requested == Vehicle.Status.IN_USE and not (vehicle and vehicle.status == requested):
            raise ValidationError({"status": "请通过出车登记进入使用中状态。"})
        if vehicle and requested and requested != vehicle.status:
            if vehicle.status == Vehicle.Status.IN_USE or VehicleUse.objects.filter(
                vehicle_id=vehicle.pk, actual_end__isnull=True
            ).exists():
                raise ValidationError({"status": "请先归还车辆，再修改状态。"})
        return attrs


class VehicleViewSet(DirectoryViewSet):
    queryset = Vehicle.objects.all()
    serializer_class = VehicleForm
    search_fields = ("plate_no", "brand", "model", "vehicle_type")
    ordering_fields = ("id", "plate_no", "current_mileage")

    def perform_destroy(self, instance):
        if instance.status == Vehicle.Status.IN_USE:
            raise DirectoryConflict("请先归还车辆。")
        super().perform_destroy(instance)


class MaintenanceForm(serializers.ModelSerializer):
    vehicle_name = serializers.CharField(source="vehicle.plate_no", read_only=True)
    vehicle_model_name = serializers.CharField(source="vehicle.display_name", read_only=True)

    class Meta:
        model = Maintenance
        fields = (
            "id", "vehicle", "vehicle_name", "vehicle_model_name", "maintenance_type", "maintenance_date",
            "description", "vendor", "cost", "mileage_at_service", "next_service_mileage",
        )

    def validate(self, attrs):
        service = attrs.get("mileage_at_service", getattr(self.instance, "mileage_at_service", None))
        next_service = attrs.get("next_service_mileage", getattr(self.instance, "next_service_mileage", None))
        if service is not None and next_service is not None and next_service <= service:
            raise ValidationError({"next_service_mileage": "下次保养里程必须大于本次维修里程。"})
        return attrs


class InsuranceForm(serializers.ModelSerializer):
    vehicle_name = serializers.CharField(source="vehicle.plate_no", read_only=True)
    vehicle_model_name = serializers.CharField(source="vehicle.display_name", read_only=True)
    coverage = serializers.SerializerMethodField()

    class Meta:
        model = Insurance
        fields = (
            "id", "vehicle", "vehicle_name", "vehicle_model_name", "company", "insurance_type", "policy_no",
            "start_date", "end_date", "premium", "coverage",
        )

    def validate(self, attrs):
        start = attrs.get("start_date", getattr(self.instance, "start_date", None))
        end = attrs.get("end_date", getattr(self.instance, "end_date", None))
        Insurance(start_date=start, end_date=end).clean()
        return attrs

    def get_coverage(self, policy):
        today = timezone.localdate()
        if today > policy.end_date:
            return "已到期"
        if today < policy.start_date:
            return "未生效"
        return "临近到期" if (policy.end_date - today).days <= 30 else "有效"


class MaintenanceViewSet(DirectoryViewSet):
    related_field = "vehicle"
    queryset = Maintenance.objects.all()
    serializer_class = MaintenanceForm
    search_fields = ("vehicle__brand", "vehicle__model", "vehicle__plate_no", "maintenance_type", "vendor")
    ordering_fields = ("id", "maintenance_date", "cost")
    ordering = ("-maintenance_date", "-id")


class InsuranceViewSet(DirectoryViewSet):
    related_field = "vehicle"
    queryset = Insurance.objects.all()
    serializer_class = InsuranceForm
    search_fields = ("vehicle__brand", "vehicle__model", "vehicle__plate_no", "policy_no", "company")
    ordering_fields = ("id", "end_date", "premium")
    ordering = ("-id",)


    @action(detail=False, methods=["get"], url_path="by-vehicle")
    def by_vehicle(self, request):
        vehicles = Vehicle.objects.order_by("id")
        policy_id = request.query_params.get("policy")
        keyword = request.query_params.get("search", "").strip()
        if policy_id:
            policy = get_object_or_404(self.get_queryset(), pk=policy_id)
            vehicles = vehicles.filter(pk=policy.vehicle_id)
        elif keyword:
            vehicles = vehicles.filter(
                Q(plate_no__icontains=keyword) | Q(brand__icontains=keyword)
                | Q(model__icontains=keyword) | Q(insurance_policies__policy_no__icontains=keyword)
                | Q(insurance_policies__company__icontains=keyword)
            ).distinct()
        vehicles = vehicles.prefetch_related(Prefetch(
            "insurance_policies",
            queryset=Insurance.objects.select_related("vehicle").order_by("-start_date", "-id"),
        ))
        today = timezone.localdate()
        results = []
        for vehicle in self.paginate_queryset(vehicles):
            policies = list(vehicle.insurance_policies.all())
            last = current_coverage(policies, today)
            if last:
                state = "临期" if (last.end_date - today).days <= NOTICE_DAYS else "在保"
            elif any(policy.end_date < today for policy in policies):
                state = "已过期"
            else:
                state = "待生效" if policies else "未投保"
            results.append({
                "id": vehicle.pk, "plate_no": vehicle.plate_no, "brand": vehicle.brand,
                "model": vehicle.model, "coverage_status": state,
                "covered_until": last.end_date if last else None,
                "next_start": min((p.start_date for p in policies if p.start_date > today), default=None)
                if last is None else None,
                "policies": self.get_serializer(policies, many=True).data,
            })
        return self.get_paginated_response(results)


class ViolationViewSet(DirectoryViewSet):
    related_field = ("vehicle", "driver")
    queryset = Violation.objects.all()
    serializer_class = ViolationForm
    search_fields = ("vehicle__brand", "vehicle__model", "vehicle__plate_no", "driver__name", "violation_type", "location")
    ordering_fields = ("id", "violation_time", "fine_amount")
    ordering = ("-violation_time", "-id")


router = SimpleRouter()
router.register("violations", ViolationViewSet)
router.register("maintenance", MaintenanceViewSet)
router.register("insurance", InsuranceViewSet)
router.register("vehicles", VehicleViewSet)
router.register("departments", DepartmentViewSet)
router.register("drivers", DriverViewSet)
router.register("accounts", AccountViewSet)
