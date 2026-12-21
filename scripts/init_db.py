"""Create a new local fleet_* database. Never reset an existing schema."""
import os
from pathlib import Path
import re
import secrets
import sys

import MySQLdb
import sqlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"

import django
django.setup()
from django.conf import settings
from django.contrib.auth.hashers import make_password


def initialize():
    cfg = settings.DATABASES["default"]
    name = cfg["NAME"] or ""
    if not re.fullmatch(r"fleet_[a-z0-9_]{1,50}", name):
        raise SystemExit("请在 backend/.env 指定 fleet_ 开头的全新数据库名。")
    if cfg["HOST"] not in ("127.0.0.1", "localhost", "::1") or not cfg["USER"]:
        raise SystemExit("请配置本机 MySQL 用户和地址。")
    db = MySQLdb.connect(host=cfg["HOST"], port=int(cfg["PORT"]), user=cfg["USER"],
                         passwd=cfg["PASSWORD"] or "", charset="utf8mb4")
    passwords = {}
    try:
        with db.cursor() as cursor:
            try:
                cursor.execute(f"CREATE DATABASE {name} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            except MySQLdb.Error as exc:
                if exc.args[0] == 1007:
                    raise SystemExit("数据库已存在，已停止。请直接启动或另选新库名。") from None
                raise
            db.select_db(name)
            for file in sorted((ROOT / "database").glob("[0-9][0-9]_*.sql")):
                print(file.name)
                for statement in sqlparse.split(file.read_text(encoding="utf-8")):
                    cursor.execute(statement)
            for username in ("qian", "dept-review-01", "admin"):
                passwords[username] = secrets.token_urlsafe(15)
                cursor.execute("UPDATE sysuser SET PasswordHash=%s WHERE UserName=%s AND PasswordHash='!'",
                               (make_password(passwords[username]), username))
                if cursor.rowcount != 1:
                    raise RuntimeError("样例账号初始化失败")
        db.commit()
    finally:
        db.close()
    return passwords


if __name__ == "__main__":
    accounts = initialize()
    print("本机测试账号及随机初始密码，仅显示一次。请单独保管，勿提交至仓库。")
    for account, password in accounts.items():
        print(account, password)
