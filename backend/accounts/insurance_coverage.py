from collections import defaultdict
from datetime import timedelta

from maintenance.models import Insurance


NOTICE_DAYS = 30


def current_coverage(policies, today):
    """Return the last policy in the uninterrupted coverage that includes today."""
    last = None
    for policy in sorted(policies, key=lambda row: (row.start_date, row.end_date, row.pk)):
        if policy.end_date < today:
            continue
        if last is None:
            if policy.start_date > today:
                break
            last = policy
        elif (policy.start_date - last.end_date).days > 1:
            break
        elif policy.end_date > last.end_date:
            last = policy
    return last


def insurance_due(today):
    policies = defaultdict(list)
    for row in Insurance.objects.filter(end_date__gte=today).only("vehicle_id", "start_date", "end_date"):
        policies[row.vehicle_id].append(row)
    deadline = today + timedelta(days=NOTICE_DAYS)
    ids = []
    for records in policies.values():
        last = current_coverage(records, today)
        if last and last.end_date <= deadline:
            ids.append(last.pk)
    return Insurance.objects.filter(pk__in=ids).order_by("end_date", "id")
