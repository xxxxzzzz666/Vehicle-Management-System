"""车辆列表和详情。正式接口要求登录，模拟验收使用独立的内存环境。"""

from rest_framework.exceptions import ValidationError
from rest_framework.generics import RetrieveAPIView
from rest_framework.permissions import IsAuthenticated

from accounts.authentication import AccountSessionAuthentication
from core.listing import StandardListView, query_value
from .models import Vehicle
from .serializers import VehicleSerializer


class VehicleReadMixin:
    authentication_classes = (AccountSessionAuthentication,)
    permission_classes = (IsAuthenticated,)
    serializer_class = VehicleSerializer
    queryset = Vehicle.objects.all()


class VehicleListView(VehicleReadMixin, StandardListView):
    search_fields = ("plate_no", "brand", "model", "vehicle_type")
    ordering_fields = ("id", "plate_no", "brand", "seat_count", "purchase_date", "current_mileage")
    ordering = ("id",)

    def get_queryset(self):
        vehicles = super().get_queryset()
        status = query_value(self.request, "status")
        if not status:
            return vehicles
        if status not in Vehicle.Status.values:
            raise ValidationError({"status": ["车辆状态应为：" + "、".join(Vehicle.Status.values)]})
        return vehicles.filter(status=status)


class VehicleDetailView(VehicleReadMixin, RetrieveAPIView):
    """根据车辆编号取得单条记录。"""
