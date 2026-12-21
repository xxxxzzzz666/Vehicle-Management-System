from django.db.models import Exists, OuterRef
from django.utils import timezone
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.authentication import AccountSessionAuthentication
from accounts.permissions import IsDriver
from trips.models import VehicleUse
from vehicles.models import Vehicle
from .models import UseApplication


def vehicle_candidates(start, end, people=None):
    reservations = UseApplication.objects.filter(
        vehicle_id=OuterRef("pk"),
        apply_status=UseApplication.Status.APPROVED,
        plan_start__lt=end,
        plan_end__gt=start,
    )
    on_road = VehicleUse.objects.filter(
        vehicle_id=OuterRef("pk"), actual_end__isnull=True,
    )
    rows = Vehicle.objects.filter(status=Vehicle.Status.IDLE).filter(
        ~Exists(reservations), ~Exists(on_road)
    )
    if people is not None:
        rows = rows.filter(seat_count__gte=people)
    return rows


class RecommendationCriteria(serializers.Serializer):
    plan_start = serializers.DateTimeField()
    plan_end = serializers.DateTimeField()
    people = serializers.IntegerField(min_value=1, max_value=2147483647)

    def validate(self, attrs):
        if attrs["plan_start"] <= timezone.now():
            raise serializers.ValidationError({"plan_start": "计划出车时间必须晚于当前时间。"})
        if attrs["plan_end"] <= attrs["plan_start"]:
            raise serializers.ValidationError({"plan_end": "归还时间必须晚于出车时间。"})
        return attrs


class Recommendations(APIView):
    authentication_classes = (AccountSessionAuthentication,)
    permission_classes = (IsDriver,)

    def get(self, request):
        criteria = RecommendationCriteria(data=request.query_params)
        criteria.is_valid(raise_exception=True)
        params = criteria.validated_data
        rows = vehicle_candidates(params["plan_start"], params["plan_end"], params["people"])
        rows = rows.order_by("seat_count", "current_mileage", "id")
        return Response(list(rows.values("id", "plate_no", "brand", "model", "seat_count")))
