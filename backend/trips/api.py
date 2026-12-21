from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from rest_framework import serializers
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.generics import get_object_or_404
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.authentication import AccountSessionAuthentication
from accounts.permissions import IsDriver
from applications.models import Cancellation, UseApplication
from vehicles.models import Vehicle
from .models import VehicleUse


class TripRecord(serializers.ModelSerializer):
    class Meta:
        model = VehicleUse
        fields = ("id", "actual_start", "actual_end", "start_mileage", "end_mileage", "use_remark")


class ReturnForm(serializers.Serializer):
    end_mileage = serializers.DecimalField(max_digits=10, decimal_places=1, min_value=Decimal("0"))
    remark = serializers.CharField(required=False, allow_blank=True, max_length=500)


class TripConflict(APIException):
    status_code = 409


class TripAction(APIView):
    authentication_classes = (AccountSessionAuthentication,)
    permission_classes = (IsDriver,)

    def lock_application(self, request, pk):
        return get_object_or_404(
            UseApplication.objects.select_for_update(), pk=pk, driver_id=request.user.driver_id
        )


class Depart(TripAction):
    @transaction.atomic
    def post(self, request, pk):
        application = self.lock_application(request, pk)
        if application.apply_status != UseApplication.Status.APPROVED:
            raise TripConflict("仅已通过的申请可以出车。")
        if application.cancellations.filter(status=Cancellation.Status.PENDING).exists():
            raise TripConflict("取消请求待确认，暂不能出车。")
        now = timezone.now()
        if not application.plan_start <= now < application.plan_end:
            raise TripConflict("请在申请获批的用车时段内登记出车。")
        vehicle = Vehicle.objects.select_for_update().get(pk=application.vehicle_id)
        if VehicleUse.objects.filter(application_id=pk).exists():
            raise TripConflict("该申请已有出车记录。")
        if vehicle.status != Vehicle.Status.IDLE or VehicleUse.objects.filter(
            vehicle_id=vehicle.pk, actual_end__isnull=True
        ).exists():
            raise TripConflict("车辆当前不可出车。")
        trip = VehicleUse.objects.create(
            application=application, driver_id=application.driver_id, vehicle=vehicle,
            actual_start=now.replace(microsecond=0), start_mileage=vehicle.current_mileage,
        )
        vehicle.refresh_from_db(fields=["status"])
        if vehicle.status != Vehicle.Status.IN_USE:
            raise TripConflict("车辆状态未同步，本次出车未保存。")
        return Response(TripRecord(trip).data, status=201)


class Return(TripAction):
    @transaction.atomic
    def post(self, request, pk):
        form = ReturnForm(data=request.data)
        form.is_valid(raise_exception=True)
        application = self.lock_application(request, pk)
        vehicle = Vehicle.objects.select_for_update().get(pk=application.vehicle_id)
        trip = VehicleUse.objects.select_for_update().filter(
            application_id=pk, driver_id=request.user.driver_id,
            vehicle_id=vehicle.pk, actual_end__isnull=True,
        ).first()
        if not trip:
            raise TripConflict("没有待归还的出车记录。")
        mileage = form.validated_data["end_mileage"]
        if mileage < max(trip.start_mileage, vehicle.current_mileage):
            raise ValidationError({"end_mileage": "归还里程不能小于出车里程或车辆当前里程。"})
        # The legacy MySQL columns store whole seconds and round fractional values.
        trip.actual_end = timezone.now().replace(microsecond=0)
        trip.end_mileage = mileage
        trip.use_remark = form.validated_data.get("remark") or trip.use_remark
        trip.clean()
        trip.save(update_fields=["actual_end", "end_mileage", "use_remark"])
        vehicle.refresh_from_db(fields=["status", "current_mileage"])
        if vehicle.status == Vehicle.Status.IN_USE or vehicle.current_mileage != mileage:
            raise TripConflict("车辆状态或里程未同步，本次归还未保存。")
        return Response(TripRecord(trip).data)
