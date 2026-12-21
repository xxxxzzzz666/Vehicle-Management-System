"""在 backend 目录执行 python -m demo，停止进程即可清空模拟数据。"""

import argparse
import os
from time import monotonic
from wsgiref.simple_server import WSGIRequestHandler, make_server


class PreviewHandler(WSGIRequestHandler):
    # 浏览器的空闲预连接不应一直阻塞单线程服务。
    timeout = 2


def main():
    parser = argparse.ArgumentParser(description="在本机验收登录、角色权限和车辆查询")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--minutes", type=int, default=0, help="到时关闭，默认手动停止")
    parser.add_argument("--open", action="store_true", help="启动后用默认浏览器打开")
    parser.add_argument("--frontend", action="store_true", help="在同一地址提供已构建的 Vue 前端")
    args = parser.parse_args()
    if not 0 <= args.port <= 65535 or args.minutes < 0:
        parser.error("请检查端口和运行分钟数。")

    os.environ["DJANGO_SETTINGS_MODULE"] = "demo.settings"
    from django.conf import settings

    # 仅模拟进程提供登录演示页面，使用正式身份校验。
    settings.ROOT_URLCONF = "demo.urls"
    if not args.frontend:
        parser.error("请使用 --frontend 启动 Vue 验收页面。")
    if args.frontend:
        from pathlib import Path

        build = Path(__file__).resolve().parents[2] / "frontend" / "dist"
        if not (build / "index.html").is_file():
            parser.error("未找到 Vue 构建文件。请先在 frontend 目录运行 npm run build。")
        settings.DEMO_FRONTEND_BUILD = build

    from django.core.wsgi import get_wsgi_application
    from .data import seed_vehicles

    app = get_wsgi_application()
    count = seed_vehicles()
    # 单线程 WSGI 复用同一个内存连接，只绑定本机回环地址。
    try:
        server = make_server("127.0.0.1", args.port, app, handler_class=PreviewHandler)
    except OSError as exc:
        parser.error(f"无法监听本机端口 {args.port}，可加 --port 8081 换用其他端口。{exc}")

    with server:
        address = f"http://127.0.0.1:{server.server_port}/"
        print(f"本地模拟验收 | {count} 辆车 | {address} | 按 Ctrl+C 关闭", flush=True)
        if args.open:
            import webbrowser
            webbrowser.open(address)
        try:
            if args.minutes:
                deadline = monotonic() + args.minutes * 60
                server.timeout = 1
                while monotonic() < deadline:
                    server.handle_request()
            else:
                server.serve_forever()
        except KeyboardInterrupt:
            pass
        print("已关闭模拟服务。")


if __name__ == "__main__":
    main()
