"""独立验收页面，复用正式业务接口。"""

from pathlib import Path

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db import connection
from django.http import FileResponse, Http404
from django.urls import include, path, re_path
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from .reader import DEMO_PASSWORD


if connection.vendor != "sqlite" or connection.settings_dict["NAME"] != ":memory:":
    raise ImproperlyConfigured("演示页面只允许使用内存库。")


@never_cache
@require_safe
def home(request):
    build = getattr(settings, "DEMO_FRONTEND_BUILD", None)
    if build:
        return FileResponse((build / "index.html").open("rb"), content_type="text/html; charset=utf-8")
    raise Http404()


@never_cache
@require_safe
def frontend_demo_accounts(request):
    from django.http import JsonResponse

    return JsonResponse({"code": 200, "data": {
        "password": DEMO_PASSWORD,
        "accounts": [
            {"username": "admin_demo", "role": "管理员"},
            {"username": "review_demo", "role": "部门审批人员"},
            {"username": "driver_demo", "role": "驾驶员"},
        ],
    }})


@require_safe
def frontend_asset(request, name):
    build = getattr(settings, "DEMO_FRONTEND_BUILD", None)
    if not build:
        raise Http404()
    assets = (build / "assets").resolve()
    asset = (assets / name).resolve()
    if not assets.is_relative_to(build.resolve()) or asset.parent != assets or not asset.is_file():
        raise Http404()
    content_type = "text/css; charset=utf-8" if name.endswith(".css") else "text/javascript; charset=utf-8"
    return FileResponse(asset.open("rb"), content_type=content_type)


urlpatterns = [
    re_path(r"^assets/(?P<name>[A-Za-z0-9_-]+[.](?:css|js))$", frontend_asset),
    path("api/demo/accounts/", frontend_demo_accounts),
    path("", home),
    path("api/", include("core.urls")),
    path("api/", include("accounts.urls")),
    path("api/applications/", include("applications.urls")),
    path("api/vehicles/", include("vehicles.urls")),
]
