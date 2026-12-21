# 本机安装与启动

[返回项目首页](../README.md) · [操作示例](user-guide.md)

以下命令使用 Windows PowerShell，起始位置为项目根目录。安装 Python 3.12 x64（含 py 启动器）、Node.js 22.12 或更新的兼容版本和 npm。完整模式还需要已启动的 MySQL 8.0 服务。

## A. 先看界面

双击 `scripts\preview.cmd`。脚本会创建项目专用虚拟环境，安装依赖，构建前端并打开 http://127.0.0.1:8200/ 。选择驾驶员、部门审批人员或管理员即可体验。预览账号只在本次进程中有效，没有连接 MySQL，部分写入和数据库触发器需在 B 模式验证。

也可在项目根目录逐行执行以下命令。完成构建后可跳过最后两行，直接进入 B。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build
Set-Location backend
..\.venv\Scripts\python.exe -m demo --frontend --port 8200
```

保持窗口打开，按 Ctrl+C 停止。从 backend 回到根目录用 `Set-Location ..`。

## B. 使用独立 MySQL 库

1. 完成上面的依赖安装与构建。准备可在本机创建专用数据库及表、索引、外键、视图、存储过程、触发器并读写数据的 MySQL 用户。配置示例中的 `fleet_user` 是占位名。仅授权目标库，日常运行可换用该库的读写账号。
2. 将 `backend/.env.example` 复制为 `backend/.env`，用编辑器填写本机用户名、密码和端口。若密码有空格或井号，请按 dotenv 规则加引号。默认库名 `fleet_local`，可换为其他以 `fleet_` 开头的小写英文、数字和下划线组合。请勿提前建库。系统环境变量优先于文件。
3. 在项目根目录执行一次初始化。

```powershell
.\.venv\Scripts\python.exe scripts\init_db.py
```

脚本仅接受本机连接，创建新库，依次执行五份 SQL，随后为三个账号分别生成随机密码。请当场单独保存密码，避免把终端截图或输出发到仓库。其余样例账号无法直接登录。SQL 已包含框架表和迁移记录，无需另外执行 migrate。

| 用户名 | 角色 | 建议验证 |
| --- | --- | --- |
| `qian` | 驾驶员 | 借还车、个人记录、模拟缴款 |
| `dept-review-01` | 行政管理部审批员 | 审批和取消确认 |
| `admin` | 管理员 | 基础资料、提醒、报表 |

4. 双击 `scripts\start-mysql.cmd`。也可执行以下命令，打开 http://127.0.0.1:8350/ 。

```powershell
Set-Location backend
..\.venv\Scripts\python.exe -m config.local_formal --port 8350
```

下次直接启动服务即可。修改前端后需重新构建。若未设置 `DJANGO_SECRET_KEY`，重启服务会使旧登录失效，但已写入 MySQL 的业务数据保留。

## 常见问题

- **数据库已存在**。脚本主动停止，不覆盖已有库。若此前成功，直接启动。若曾中断，先排查权限或 SQL 错误，再使用一个新库名。
- **端口被占用**。在命令行改用 `--port 8351` 并访问相同端口，三个标签页使用同一网址。
- **找不到前端文件**。确认根目录下已有 `frontend/dist/index.html`。首次构建需能访问 npm 包源。
- **申请未显示登记出车**。确认驾驶员已获批、到达计划时间、尚未出车且没有待处理的取消请求。时间按北京时间显示。
- **登录后没有预期提醒**。保单和行程按当前日期计算，历史样例不会一直临期。可在独立库中录入新的测试保单。
