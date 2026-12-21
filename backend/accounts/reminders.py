from datetime import timedelta

from django.db.models import Exists, F, OuterRef, Subquery
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView

from applications.models import Cancellation, UseApplication
from maintenance.models import Maintenance
from vehicles.models import Vehicle
from violations.models import Violation
from .insurance_coverage import insurance_due
from .models import SysUser
from .views import AccountViewMixin


PREVIEW_COUNT = 10


def group(kind, rows, *fields):
    return {
        "kind": kind,
        "count": rows.count(),
        "items": list(rows.values(*fields)[:PREVIEW_COUNT]),
    }


def administrator_reminders(today):
    schedule = Maintenance.objects.filter(
        vehicle_id=OuterRef("pk"), maintenance_date__lte=today,
        next_service_mileage__isnull=False,
    ).order_by("-maintenance_date", "-id")
    service_due = Vehicle.objects.exclude(status=Vehicle.Status.DISABLED).annotate(
        schedule_id=Subquery(schedule.values("id")[:1]),
        service_mileage=Subquery(schedule.values("next_service_mileage")[:1])
    ).filter(current_mileage__gte=F("service_mileage")).order_by("id")
    return [
        group("insurance_due", insurance_due(today), "id", "vehicle__brand", "vehicle__model", "vehicle__plate_no", "policy_no", "end_date"),
        group("service_due", service_due, "id", "schedule_id", "brand", "model", "plate_no", "current_mileage", "service_mileage"),
    ]


def approver_reminders(account_id):
    cancellation = Cancellation.objects.filter(application_id=OuterRef("pk"), status=Cancellation.Status.PENDING)
    applications = UseApplication.objects.filter(
        department__approver_id=account_id, apply_status=UseApplication.Status.PENDING,
    ).annotate(cancellation_pending=Exists(cancellation)).filter(cancellation_pending=False)
    requests = Cancellation.objects.filter(
        status=Cancellation.Status.PENDING, application__department__approver_id=account_id,
    )
    return [
        group("application_review", applications.order_by("apply_time", "id"),
              "id", "driver__name", "department__name", "purpose", "vehicle__brand", "vehicle__model", "vehicle__plate_no"),
        group("cancellation_review", requests.order_by("requested_at", "id"),
              "id", "application_id", "application__driver__name", "reason",
              "application__vehicle__brand", "application__vehicle__model", "application__vehicle__plate_no"),
    ]


def driver_reminders(driver_id, now):
    violations = Violation.objects.filter(
        driver_id=driver_id,
        handle_status__in=(Violation.Status.PENDING, Violation.Status.PROCESSING),
    ).order_by("-violation_time", "-id")
    trips = UseApplication.objects.filter(
        driver_id=driver_id, apply_status=UseApplication.Status.APPROVED,
        plan_start__lte=now + timedelta(hours=24), plan_end__gt=now, trips__isnull=True,
    ).exclude(cancellations__status=Cancellation.Status.PENDING).order_by("plan_start", "id")
    return [
        group("driver_violations", violations, "id", "vehicle__brand", "vehicle__model", "vehicle__plate_no", "violation_type", "handle_status"),
        group("driver_departures", trips, "id", "vehicle__brand", "vehicle__model", "vehicle__plate_no", "purpose", "plan_start", "plan_end"),
    ]


class Reminders(AccountViewMixin, APIView):
    def get(self, request):
        user = request.user
        now = timezone.now()
        if user.role == SysUser.Role.ADMIN:
            groups = administrator_reminders(timezone.localdate(now))
        elif user.role == SysUser.Role.APPROVER:
            groups = approver_reminders(user.id)
        else:
            groups = driver_reminders(user.driver_id, now)
        return Response({"groups": groups, "count": sum(item["count"] for item in groups)})
