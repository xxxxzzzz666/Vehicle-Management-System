from django.db import transaction
from django.utils import timezone
from rest_framework import serializers
from rest_framework.generics import get_object_or_404
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.authentication import AccountSessionAuthentication
from accounts.models import Department
from accounts.permissions import IsDepartmentApprover, IsDriver
from trips.models import VehicleUse
from .models import Cancellation, UseApplication
from .workflow import ApplicationConflict


class CancellationData(serializers.ModelSerializer):
    class Meta:
        model = Cancellation
        fields = ("id", "reason", "status", "requested_at", "reviewer", "resolved_at", "comment")


class Reason(serializers.Serializer):
    reason = serializers.CharField(max_length=500)


class Resolution(serializers.Serializer):
    decision = serializers.ChoiceField(choices=("confirm", "reject"))
    comment = serializers.CharField(max_length=500, required=False, allow_blank=True)

    def validate(self, attrs):
        if attrs["decision"] == "reject" and not attrs.get("comment"):
            raise serializers.ValidationError({"comment": "请填写拒绝原因。"})
        return attrs


class RequestCancellation(APIView):
    authentication_classes = (AccountSessionAuthentication,)
    permission_classes = (IsDriver,)

    @transaction.atomic
    def post(self, request, pk):
        form = Reason(data=request.data)
        form.is_valid(raise_exception=True)
        row = get_object_or_404(
            UseApplication.objects.select_for_update(), pk=pk, driver_id=request.user.driver_id
        )
        if row.apply_status not in (UseApplication.Status.PENDING, UseApplication.Status.APPROVED):
            raise ApplicationConflict("当前申请状态不可取消。")
        if VehicleUse.objects.filter(application_id=pk).exists():
            raise ApplicationConflict("车辆已有出车记录，不能取消。")
        if row.cancellations.filter(status=Cancellation.Status.PENDING).exists():
            raise ApplicationConflict("已有待确认的取消请求。")
        entry = row.cancellations.create(reason=form.validated_data["reason"])
        return Response(CancellationData(entry).data, status=201)


class ResolveCancellation(APIView):
    authentication_classes = (AccountSessionAuthentication,)
    permission_classes = (IsDepartmentApprover,)

    @transaction.atomic
    def post(self, request, pk, cancellation_id):
        form = Resolution(data=request.data)
        form.is_valid(raise_exception=True)
        row = get_object_or_404(UseApplication.objects.select_for_update(), pk=pk)
        get_object_or_404(
            Department.objects.select_for_update(), pk=row.department_id, approver_id=request.user.id
        )
        entry = get_object_or_404(row.cancellations, pk=cancellation_id)
        if entry.status != Cancellation.Status.PENDING:
            raise ApplicationConflict("取消请求已处理。")
        if VehicleUse.objects.filter(application_id=pk).exists():
            raise ApplicationConflict("车辆已有出车记录。")
        confirmed = form.validated_data["decision"] == "confirm"
        if confirmed:
            row.apply_status = UseApplication.Status.CANCELLED
            row.save(update_fields=["apply_status"])
        entry.status = Cancellation.Status.CONFIRMED if confirmed else Cancellation.Status.REJECTED
        entry.reviewer_id = request.user.id
        entry.resolved_at = timezone.now()
        entry.comment = form.validated_data.get("comment") or ""
        entry.save(update_fields=["status", "reviewer", "resolved_at", "comment"])
        return Response(CancellationData(entry).data)
