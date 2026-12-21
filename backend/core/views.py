from django.utils import timezone
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView


class HealthView(APIView):
    """检查 API 能否响应，不查询业务数据库。"""

    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({
            "status": "ok",
            "service": "车辆管理系统",
            "time": timezone.localtime().isoformat(timespec="seconds"),
        })