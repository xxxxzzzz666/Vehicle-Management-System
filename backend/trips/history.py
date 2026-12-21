from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache

from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated

from accounts.authentication import AccountSessionAuthentication
from accounts.models import SysUser
from core.listing import StandardListView, query_value
from .api import TripRecord
from .models import VehicleUse


class HistoryFilters(serializers.Serializer):
    start = serializers.DateField(required=False)
    end = serializers.DateField(required=False)
    status = serializers.ChoiceField(choices=("open", "returned"), required=False)

    def validate(self, attrs):
        start, end = attrs.get("start"), attrs.get("end")
        if start and end and end < start:
            raise ValidationError({"end": "结束日期不能早于开始日期。"})
        if end == datetime.max.date():
            raise ValidationError({"end": "结束日期超出可查询范围。"})
        return attrs


class HistoryRecord(TripRecord):
    plate_no = serializers.CharField(source="vehicle.plate_no", read_only=True)
    vehicle_model_name = serializers.CharField(source="vehicle.display_name", read_only=True)
    driver_name = serializers.CharField(source="driver.name", read_only=True)
    application_id = serializers.IntegerField(read_only=True, allow_null=True)

    class Meta(TripRecord.Meta):
        fields = TripRecord.Meta.fields + ("plate_no", "vehicle_model_name", "driver_name", "application_id")


@method_decorator(never_cache, name='dispatch')
class TripHistory(StandardListView):
    authentication_classes = (AccountSessionAuthentication,)
    serializer_class = HistoryRecord
    permission_classes = (IsAuthenticated,)
    search_fields = ("vehicle__brand", "vehicle__model", "vehicle__plate_no", "driver__name")
    ordering_fields = ("id", "actual_start", "actual_end")
    ordering = ("-actual_start", "-id")

    def get_queryset(self):
        user = self.request.user
        rows = VehicleUse.objects.select_related("driver", "vehicle")
        if user.role == SysUser.Role.DRIVER:
            rows = rows.filter(driver_id=user.driver_id)
        elif user.role != SysUser.Role.ADMIN:
            raise PermissionDenied()

        values = {key: query_value(self.request, key) for key in ("start", "end", "status")}
        filters = HistoryFilters(data={key: value for key, value in values.items() if value is not None})
        filters.is_valid(raise_exception=True)
        data = filters.validated_data
        zone = ZoneInfo("Asia/Shanghai")
        if "start" in data:
            rows = rows.filter(actual_start__gte=datetime.combine(data["start"], time.min, zone))
        if "end" in data:
            cutoff = datetime.combine(data["end"] + timedelta(days=1), time.min, zone)
            rows = rows.filter(actual_start__lt=cutoff)
        if "status" in data:
            rows = rows.filter(actual_end__isnull=data["status"] == "open")
        return rows
