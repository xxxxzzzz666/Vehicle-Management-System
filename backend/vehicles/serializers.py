from rest_framework import serializers

from .models import Vehicle


class VehicleSerializer(serializers.ModelSerializer):
    """仅输出车辆基本资料，不展开申请、驾驶员等关联信息。"""

    class Meta:
        model = Vehicle
        fields = (
            "id", "plate_no", "brand", "model", "vehicle_type",
            "purchase_date", "seat_count", "current_mileage", "status",
        )
        read_only_fields = fields
