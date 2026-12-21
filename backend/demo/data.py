"""完全虚构的验收车辆。记录只存放在当前进程的内存中。"""

from datetime import date
from decimal import Decimal

from django.db import connection


def seed_vehicles():
    from vehicles.models import Vehicle
    from .reader import seed_readers

    if connection.vendor != "sqlite" or connection.settings_dict["NAME"] != ":memory:":
        raise RuntimeError("只允许在 SQLite 内存库中生成样例。")

    with connection.schema_editor() as editor:
        editor.create_model(Vehicle)

    # 品牌、型号、车辆类型、座位数、当前里程、车辆状态
    rows = [
        ("比亚迪", "秦 PLUS", "轿车", 5, "12680.5", "空闲"),
        ("丰田", "凯美瑞", "轿车", 5, "26315.0", "使用中"),
        ("别克", "GL8", "商务车", 7, "48212.3", "空闲"),
        ("大众", "途观 L", "SUV", 5, "31869.0", "维修中"),
        ("比亚迪", "宋 PLUS", "SUV", 5, "17820.6", "使用中"),
        ("本田", "雅阁", "轿车", 5, "40335.8", "空闲"),
        ("广汽传祺", "M8", "商务车", 7, "21603.2", "空闲"),
        ("红旗", "H5", "轿车", 5, "8970.0", "空闲"),
        ("丰田", "汉兰达", "SUV", 7, "63752.4", "停用"),
        ("吉利", "星瑞", "轿车", 5, "22103.1", "使用中"),
        ("比亚迪", "汉 EV", "轿车", 5, "31758.5", "空闲"),
        ("本田", "奥德赛", "商务车", 7, "57619.9", "空闲"),
        ("大众", "帕萨特", "轿车", 5, "37682.0", "使用中"),
        ("长安", "CS75 PLUS", "SUV", 5, "18253.7", "空闲"),
        ("五菱", "宏光 S", "客车", 7, "72612.5", "维修中"),
        ("吉利", "博越 L", "SUV", 5, "32672.1", "空闲"),
        ("比亚迪", "海豹", "轿车", 5, "12680.5", "空闲"),
        ("丰田", "赛那", "商务车", 7, "25109.0", "使用中"),
        ("江铃", "全顺", "客车", 9, "75301.4", "停用"),
        ("上汽大通", "G10", "商务车", 7, "39103.7", "空闲"),
        ("红旗", "HS5", "SUV", 5, "19008.8", "使用中"),
        ("大众", "迈腾", "轿车", 5, "38902.0", "空闲"),
        ("比亚迪", "唐 DM-i", "SUV", 7, "28750.2", "空闲"),
        ("本田", "CR-V", "SUV", 5, "16900.0", "空闲"),
    ]
    vehicles = [
        Vehicle(
            id=i, plate_no=f"模拟-A{i:03d}", brand=brand, model=model,
            vehicle_type=kind, seat_count=seats, current_mileage=Decimal(mileage),
            status=status, purchase_date=date(2020 + (i % 6), i % 12 + 1, i + 1),
        )
        for i, (brand, model, kind, seats, mileage, status) in enumerate(rows, 1)
    ]
    Vehicle.objects.bulk_create(vehicles)
    seed_readers()
    # 删除基础资料时，Django 会检查所有受保护的业务外键。
    from django.apps import apps
    with connection.schema_editor() as editor:
        for app in ("applications", "trips", "maintenance", "violations"):
            for model in apps.get_app_config(app).get_models():
                editor.create_model(model)
    from .trip_samples import seed_trip_sample
    seed_trip_sample()
    from .reminder_samples import seed_reminder_samples
    seed_reminder_samples()
    return len(vehicles)
