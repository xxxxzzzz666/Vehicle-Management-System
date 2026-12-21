from django.db import transaction
from django.utils import timezone
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.generics import RetrieveAPIView, get_object_or_404
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.authentication import AccountSessionAuthentication
from accounts.models import Department, SysUser
from core.listing import StandardListView, positive_number, query_value
from drivers.models import Driver
from trips.api import TripRecord
from vehicles.models import Vehicle
from .models import Cancellation, UseApplication
from .cancellation import CancellationData
from .workflow import ApplicationConflict
from .recommend import vehicle_candidates


class ApplicationData(serializers.ModelSerializer):
    trip = serializers.SerializerMethodField()
    cancellations = CancellationData(many=True, read_only=True)
    people = serializers.IntegerField(
        min_value=1, max_value=2147483647, required=False, write_only=True
    )

    def get_trip(self, application):
        trips = list(application.trips.all())
        latest = max(trips, key=lambda trip: trip.pk, default=None)
        return TripRecord(latest).data if latest else None

    plate = serializers.CharField(source="vehicle.plate_no", read_only=True)
    vehicle_model_name = serializers.CharField(source="vehicle.display_name", read_only=True)
    applicant = serializers.CharField(source="driver.name", read_only=True)
    department_name = serializers.CharField(source="department.name", read_only=True)

    class Meta:
        model = UseApplication
        fields = (
            "id", "driver", "applicant", "vehicle", "plate", "vehicle_model_name", "department", "department_name",
            "purpose", "destination", "plan_start", "plan_end", "apply_status", "apply_time",
            "reviewer", "approval_time", "approval_comment", "trip", "cancellations", "people",
        )
        read_only_fields = (
            "driver", "department", "apply_status", "apply_time", "reviewer",
            "approval_time", "approval_comment",
        )

    def validate(self, attrs):
        UseApplication(plan_start=attrs['plan_start'], plan_end=attrs['plan_end']).clean()
        if attrs["plan_start"] <= timezone.now():
            raise ValidationError({"plan_start": "计划出车时间必须晚于当前时间。"})
        return attrs


    def create(self, validated_data):
        validated_data.pop("people", None)
        return super().create(validated_data)


class Decision(serializers.Serializer):
    decision = serializers.ChoiceField(choices=("approve", "reject"))
    comment = serializers.CharField(max_length=500, required=False, allow_blank=True)

    def validate(self, attrs):
        if attrs["decision"] == "reject" and not attrs.get("comment"):
            raise ValidationError({"comment": "请填写拒绝原因。"})
        return attrs


class ApplicationAccess:
    authentication_classes = (AccountSessionAuthentication,)
    permission_classes = (IsAuthenticated,)
    serializer_class = ApplicationData

    def get_queryset(self):
        user = self.request.user
        rows = UseApplication.objects.select_related("driver", "vehicle", "department").prefetch_related("trips", "cancellations")
        if user.role == SysUser.Role.DRIVER:
            return rows.filter(driver_id=user.driver_id)
        if user.role == SysUser.Role.APPROVER:
            return rows.filter(department__approver_id=user.id)
        if user.role == SysUser.Role.ADMIN:
            return rows
        return rows.none()


class ApplicationList(ApplicationAccess, StandardListView):
    search_fields = ("purpose", "destination", "vehicle__brand", "vehicle__model", "vehicle__plate_no", "driver__name")
    ordering_fields = ("id", "apply_time", "plan_start")
    ordering = ("-id",)

    def get_queryset(self):
        rows = super().get_queryset()
        application_id = positive_number(self.request, "id", None)
        if application_id is not None:
            rows = rows.filter(pk=application_id)
        status = query_value(self.request, "status")
        if status == "cancel_pending":
            return rows.filter(cancellations__status=Cancellation.Status.PENDING).distinct()
        if status:
            if status not in UseApplication.Status.values:
                raise ValidationError({"status": "请选择有效的申请状态。"})
            rows = rows.filter(apply_status=status)
        return rows

    @transaction.atomic
    def post(self, request):
        if request.user.role != SysUser.Role.DRIVER:
            raise PermissionDenied()
        form = self.get_serializer(data=request.data)
        form.is_valid(raise_exception=True)
        driver = get_object_or_404(Driver.objects.select_for_update(), pk=request.user.driver_id)
        vehicle = get_object_or_404(Vehicle.objects.select_for_update(), pk=form.validated_data["vehicle"].pk)
        data = form.validated_data
        available = vehicle_candidates(data["plan_start"], data["plan_end"], data.get("people"))
        if not available.filter(pk=vehicle.pk).exists():
            raise ValidationError({"vehicle": "该车辆当前不可选，或时段、座位数不符合要求。"})
        application = form.save(driver=driver, department_id=driver.department_id, vehicle=vehicle)
        # MySQL does not return the database-generated apply_time with the insert.
        application.refresh_from_db(fields=["apply_time"])
        return Response(form.data, status=201)


class ApplicationDetail(ApplicationAccess, RetrieveAPIView):
    pass


class Review(ApplicationAccess, APIView):
    @transaction.atomic
    def post(self, request, pk):
        if request.user.role != SysUser.Role.APPROVER:
            raise PermissionDenied()
        form = Decision(data=request.data)
        form.is_valid(raise_exception=True)
        row = get_object_or_404(UseApplication.objects.select_for_update(), pk=pk)
        get_object_or_404(Department.objects.select_for_update(), pk=row.department_id, approver_id=request.user.id)
        if row.apply_status != UseApplication.Status.PENDING:
            raise ApplicationConflict("该申请已经处理，请刷新。")
        if row.cancellations.filter(status=Cancellation.Status.PENDING).exists():
            raise ApplicationConflict("请先处理待确认的取消请求。")
        approved = form.validated_data["decision"] == "approve"
        if approved:
            vehicle = Vehicle.objects.select_for_update().get(pk=row.vehicle_id)
            overlap = UseApplication.objects.select_for_update().filter(
                vehicle_id=vehicle.id, apply_status=UseApplication.Status.APPROVED,
                plan_start__lt=row.plan_end, plan_end__gt=row.plan_start,
            ).exists()
            if overlap:
                raise ApplicationConflict("该时段已有获批的车辆申请。")
            if row.plan_start <= timezone.now():
                raise ApplicationConflict("计划出车时间已过。")
            if vehicle.status in (Vehicle.Status.MAINTENANCE, Vehicle.Status.DISABLED):
                raise ApplicationConflict("该车辆停用或维修中。")
        row.apply_status = UseApplication.Status.APPROVED if approved else UseApplication.Status.REJECTED
        row.reviewer_id = request.user.id
        row.approval_time = timezone.now()
        row.approval_comment = form.validated_data.get("comment") or None
        row.save(update_fields=["apply_status", "reviewer", "approval_time", "approval_comment"])
        return Response(ApplicationData(row).data)
