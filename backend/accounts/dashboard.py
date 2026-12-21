import csv
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.db.models import Count
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import serializers
from rest_framework.response import Response

from applications.models import Cancellation, UseApplication
from .insurance_coverage import insurance_due
from trips.models import VehicleUse
from vehicles.models import Vehicle
from violations.models import Violation
from .permissions import IsAdministrator
from .views import AccountViewMixin
from .workbook import usage_workbook
from rest_framework.views import APIView


SHANGHAI = ZoneInfo("Asia/Shanghai")


class ReportingPeriod(serializers.Serializer):
    start = serializers.DateField(required=False)
    end = serializers.DateField(required=False)

    def validate(self, values):
        today = timezone.localdate(timezone=SHANGHAI)
        end = values.get("end", today)
        start = values.get("start", end - timedelta(days=min(29, end.toordinal() - 1)))
        if end < start:
            raise serializers.ValidationError({"end": "结束日期不能早于开始日期。"})
        if end == datetime.max.date():
            raise serializers.ValidationError({"end": "结束日期超出可查询范围。"})
        return {"start": start, "end": end}


def usage_report(vehicles, start, end):
    start_time = datetime.combine(start, time.min, SHANGHAI)
    cutoff = datetime.combine(end + timedelta(days=1), time.min, SHANGHAI)
    uses = VehicleUse.objects.filter(actual_start__gte=start_time, actual_start__lt=cutoff)
    counts = dict(uses.values("vehicle_id").annotate(count=Count("id")).values_list("vehicle_id", "count"))
    total = sum(counts.values())
    ranking = [
        {
            "vehicle_id": vehicle["id"],
            "plate_no": vehicle["plate_no"],
            "count": counts.get(vehicle["id"], 0),
            "share_percent": round(counts.get(vehicle["id"], 0) * 100 / total, 2) if total else 0,
        }
        for vehicle in vehicles
    ]
    ranking.sort(key=lambda row: (-row["count"], row["vehicle_id"]))
    return {"total": total, "vehicles": ranking}


class Dashboard(AccountViewMixin, APIView):
    permission_classes = (IsAdministrator,)

    def get(self, request):
        period = ReportingPeriod(data=request.query_params)
        period.is_valid(raise_exception=True)
        start, end = (period.validated_data[key] for key in ("start", "end"))
        today = timezone.localdate(timezone=SHANGHAI)
        vehicles = list(Vehicle.objects.order_by("id").values("id", "plate_no", "status"))
        states = dict.fromkeys(Vehicle.Status.values, 0)
        for vehicle in vehicles:
            state = vehicle["status"]
            states[state] = states.get(state, 0) + 1

        usage = usage_report(vehicles, start, end)

        expiring = insurance_due(today)
        return Response({
            "period": {"start": start, "end": end},
            "snapshot_date": today,
            "fleet": {"total": len(vehicles), "by_status": states},
            "pending_applications": UseApplication.objects.filter(apply_status=UseApplication.Status.PENDING).count(),
            "pending_cancellations": Cancellation.objects.filter(status=Cancellation.Status.PENDING).count(),
            "open_violations": Violation.objects.filter(handle_status__in=(
                Violation.Status.PENDING, Violation.Status.PROCESSING,
            )).count(),
            "expiring_insurance": {
                "count": expiring.count(),
                "items": list(expiring.values("id", "policy_no", "end_date", "vehicle__brand", "vehicle__model", "vehicle__plate_no")[:10]),
            },
            "vehicle_usage": usage,
        })



def spreadsheet_text(value):
    # CSV quoting alone does not prevent spreadsheet formula interpretation.
    if value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n")):
        return "'" + value
    return value


class UsageCSV(AccountViewMixin, APIView):
    permission_classes = (IsAdministrator,)

    def get(self, request):
        period = ReportingPeriod(data=request.query_params)
        period.is_valid(raise_exception=True)
        start, end = (period.validated_data[key] for key in ("start", "end"))
        vehicles = list(Vehicle.objects.values("id", "plate_no"))
        usage = usage_report(vehicles, start, end)

        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="vehicle-usage-{start.isoformat()}-{end.isoformat()}.csv"'
        response.write("\ufeff")
        writer = csv.writer(response)
        writer.writerow(("开始日期", "结束日期", "车辆编号", "车牌号", "使用次数", "同期总次数", "占比（%）"))
        for row in usage["vehicles"]:
            writer.writerow((
                start, end, row["vehicle_id"], spreadsheet_text(row["plate_no"]),
                row["count"], usage["total"], f"{row['share_percent']:.2f}",
            ))
        return response


class UsageExcel(AccountViewMixin, APIView):
    permission_classes = (IsAdministrator,)

    def get(self, request):
        period = ReportingPeriod(data=request.query_params)
        period.is_valid(raise_exception=True)
        start, end = (period.validated_data[key] for key in ("start", "end"))
        vehicles = list(Vehicle.objects.values("id", "plate_no"))
        content = usage_workbook(start, end, usage_report(vehicles, start, end))
        response = HttpResponse(content, content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        response["Content-Disposition"] = f'attachment; filename="vehicle-usage-{start.isoformat()}-{end.isoformat()}.xlsx"'
        return response
