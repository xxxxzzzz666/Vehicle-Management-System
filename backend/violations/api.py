from django.db import transaction
from django.utils import timezone
from rest_framework import serializers
from rest_framework.generics import get_object_or_404
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.authentication import AccountSessionAuthentication
from accounts.permissions import IsDriver
from core.listing import StandardListView
from .models import Violation


class ViolationForm(serializers.ModelSerializer):
    vehicle_name = serializers.CharField(source="vehicle.plate_no", read_only=True)
    vehicle_model_name = serializers.CharField(source="vehicle.display_name", read_only=True)
    driver_name = serializers.CharField(source="driver.name", read_only=True, default=None)

    class Meta:
        model = Violation
        fields = (
            "id", "vehicle", "vehicle_name", "vehicle_model_name", "driver", "driver_name", "violation_type",
            "violation_time", "location", "fine_amount", "handle_status", "handle_date",
        )

    def validate(self, attrs):
        if self.instance and not {"violation_time", "handle_status", "handle_date"}.intersection(attrs):
            return attrs
        occurred = attrs.get("violation_time", getattr(self.instance, "violation_time", None))
        handled = attrs.get("handle_date", getattr(self.instance, "handle_date", None))
        state = attrs.get("handle_status", getattr(self.instance, "handle_status", Violation.Status.PENDING))
        if occurred and occurred > timezone.now():
            raise serializers.ValidationError({"violation_time": "违章时间不能晚于当前时间。"})
        if state == Violation.Status.RESOLVED:
            if handled is None:
                raise serializers.ValidationError({"handle_date": "请填写处理日期。"})
            if occurred and handled < timezone.localdate(occurred):
                raise serializers.ValidationError({"handle_date": "处理日期不能早于违章日期。"})
            if handled > timezone.localdate():
                raise serializers.ValidationError({"handle_date": "处理日期不能晚于今天。"})
        elif handled is not None:
            raise serializers.ValidationError({"handle_date": "仅已处理记录可以填写处理日期。"})
        return attrs


class OwnViolations(StandardListView):
    authentication_classes = (AccountSessionAuthentication,)
    permission_classes = (IsDriver,)
    serializer_class = ViolationForm
    ordering = ("-violation_time", "-id")
    ordering_fields = ("id", "violation_time")
    search_fields = ("vehicle__brand", "vehicle__model", "vehicle__plate_no", "violation_type", "location")

    def get_queryset(self):
        rows = Violation.objects.filter(driver_id=self.request.user.driver_id).select_related("vehicle", "driver")
        record_id = self.request.query_params.get("id")
        if record_id is None:
            return rows
        if not record_id.isascii() or not record_id.isdecimal() or len(record_id) > 10:
            raise serializers.ValidationError({"id": "请输入有效的记录编号。"})
        return rows.filter(pk=int(record_id))



class SimulateViolationPayment(APIView):
    authentication_classes = (AccountSessionAuthentication,)
    permission_classes = (IsDriver,)

    @transaction.atomic
    def post(self, request, pk):
        row = get_object_or_404(
            Violation.objects.select_for_update(), pk=pk, driver_id=request.user.driver_id,
        )
        if not (row.violation_type or "").startswith("【测试】"):
            raise serializers.ValidationError({"detail": "仅标记为测试的违章可以模拟支付。"})
        if row.handle_status != Violation.Status.RESOLVED:
            row.handle_status = Violation.Status.RESOLVED
            row.handle_date = timezone.localdate()
            row.save(update_fields=["handle_status", "handle_date"])
        return Response({"id": row.pk, "handle_status": row.handle_status, "handle_date": row.handle_date})
