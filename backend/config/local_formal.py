"""Serve the built Vue app and actual data on the local machine."""
import argparse
import os
from pathlib import Path

import socket

from wsgiref.simple_server import WSGIServer, make_server


class LocalFormalServer(WSGIServer):
    allow_reuse_address = False

    def server_bind(self):
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


parser = argparse.ArgumentParser()
build_dir = Path(__file__).resolve().parents[2] / "frontend" / "dist"
parser.add_argument("--build", type=Path, default=build_dir)
parser.add_argument("--open", action="store_true", help="启动后打开网页")
parser.add_argument("--port", type=int, default=8350)
parser.add_argument("--minutes", type=int, default=0)
args = parser.parse_args()
if not (args.build / "index.html").is_file() or not 1 <= args.port <= 65535 or args.minutes < 0:
    parser.error("Invalid build directory, port or duration.")

os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"


import django
from django.conf import settings
from django.core.wsgi import get_wsgi_application
from django.db import connection
from django.http import FileResponse, Http404
from django.urls import include, path, re_path
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

settings.DEBUG = False
settings.ALLOWED_HOSTS = ["127.0.0.1", "localhost"]
settings.ROOT_URLCONF = __name__
settings.SESSION_COOKIE_NAME = f"vehicle_live_session_{args.port}"
settings.CSRF_COOKIE_NAME = f"vehicle_live_csrf_{args.port}"
settings.DATABASES["default"]["CONN_MAX_AGE"] = 0
LIVE_DB = settings.DATABASES["default"]["NAME"]
if not LIVE_DB or not LIVE_DB.startswith("fleet_"):
    raise RuntimeError("请使用独立的 fleet_ 数据库，详见 docs/installation.md")
django.setup()

from demo.__main__ import PreviewHandler

if connection.vendor != "mysql" or connection.settings_dict["NAME"] != LIVE_DB:
    raise RuntimeError("This preview can only open the designated MySQL business database.")
if connection.settings_dict["HOST"].lower() not in {"127.0.0.1", "localhost", "::1"}:
    raise RuntimeError("Only a local MySQL connection may be used.")
with connection.cursor() as cursor:
    cursor.execute("SELECT DATABASE()")
    if cursor.fetchone()[0] != LIVE_DB:
        raise RuntimeError("The selected MySQL schema is not the configured database.")

@never_cache
@require_safe
def home(request):
    return FileResponse((args.build / "index.html").open("rb"), content_type="text/html; charset=utf-8")

@require_safe
def asset(request, name):
    directory = (args.build / "assets").resolve()
    target = (directory / name).resolve()
    if target.parent != directory or not target.is_file():
        raise Http404()
    media = "text/css" if name.endswith(".css") else "text/javascript"
    return FileResponse(target.open("rb"), content_type=media + "; charset=utf-8")

urlpatterns = [
    path("", home),
    re_path(r"^assets/(?P<name>[A-Za-z0-9_-]+[.](?:css|js))$", asset),
    path("", include("config.urls")),
]

if __name__ == "__main__":
    from time import monotonic

    app = get_wsgi_application()
    with make_server("127.0.0.1", args.port, app, server_class=LocalFormalServer, handler_class=PreviewHandler) as server:
        connection.close()
        print(f"本机示例库 {LIVE_DB} | http://127.0.0.1:{args.port}/", flush=True)
        if args.open:
            import webbrowser

            webbrowser.open(f"http://127.0.0.1:{args.port}/")
        try:
            if args.minutes:
                end = monotonic() + args.minutes * 60
                server.timeout = 1
                while monotonic() < end:
                    server.handle_request()
            else:
                server.serve_forever()
        except KeyboardInterrupt:
            print("已关闭本机本机服务。")
