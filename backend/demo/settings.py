"""隔离的测试配置。只复用项目的路由、中间件和响应规则。"""

import os
import secrets

# 不加载桌面工程的数据库凭据。
os.environ["PYTHON_DOTENV_DISABLED"] = "1"

from config.settings import (
    AUTH_PASSWORD_VALIDATORS,
    CORS_ALLOWED_ORIGINS,
    CORS_ALLOW_HEADERS,
    DEFAULT_AUTO_FIELD,
    INSTALLED_APPS,
    LANGUAGE_CODE,
    MIDDLEWARE,
    REST_FRAMEWORK,
    ROOT_URLCONF,
    STATIC_URL,
    TEMPLATES,
    TIME_ZONE,
    USE_I18N,
    USE_TZ,
)

SECRET_KEY = secrets.token_urlsafe(48)
DEBUG = False
ALLOWED_HOSTS = ["127.0.0.1", "localhost", "testserver"]
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
        "TIME_ZONE": TIME_ZONE,
        "TEST": {"NAME": ":memory:", "MIGRATE": False},
    }
}

# 仅本机演示进程使用内存会话，车辆和账号数据仍为只读。
SESSION_ENGINE = "django.contrib.sessions.backends.cache"
SESSION_COOKIE_NAME = f"vehicle_session_{os.getpid()}"
CSRF_COOKIE_NAME = f"vehicle_csrf_{os.getpid()}"
