# 系统架构与接口

[首页](../README.md) · [数据库设计](database-design.md)

```mermaid
flowchart LR
    A[Vue 3 工作台] -->|同源 JSON 请求| B[Django REST Framework]
    B --> C[会话和角色校验]
    C --> D[申请审批与用车服务]
    D -->|ORM 事务| E[(MySQL)]
    E --> F[触发器同步车辆状态与里程]
```

## 一次借车怎样写入数据库

1. [前端请求模块](../frontend/src/api.js)在各标签页保存独立标识。支持 Web Locks 的浏览器还会检查复制标签页时的标识冲突。写入前先取得 CSRF 令牌。
2. [会话中间件](../backend/accounts/tab_session.py)按标签页区分会话与 CSRF Cookie。服务端依据登录身份和记录归属授权。前端仅在适合刷新的页面轮询，计时间隔为 3 秒，切回标签页也会刷新。
3. [选车逻辑](../backend/applications/recommend.py)排除冲突车辆，按座位数、累计里程及编号排序。审批和出车时重新检查条件。
4. [行程接口](../backend/trips/api.py)负责登记实际行程。MySQL 触发器同步车辆档案。审批结果、实际行程和当前车辆状态可分别查询。

## 常用请求路径

以下路径以 `/api/` 为前缀。`{id}` 代表对应业务编号。

| 路径 | 用途 |
| --- | --- |
| `auth/csrf/`、`auth/login/`、`auth/me/`、`auth/logout/` | 登录、身份检查和退出 |
| `auth/profile/`、`auth/change-password/` | 个人资料和密码 |
| `vehicles/`、`applications/recommendations/` | 查车与筛选 |
| `applications/`、`applications/{id}/review/` | 申请与部门审批 |
| `applications/{id}/cancel/`、`applications/{id}/cancel/{cid}/review/` | 申请取消与确认 |
| `applications/{id}/depart/`、`applications/{id}/return/` | 登记出车与归还 |
| `trip-history/`、`reminders/` | 用车记录和提醒 |
| `accounts/my-violations/`、`accounts/my-violations/{id}/simulate-payment/` | 本人违章及模拟缴费 |
| `manage/` 下的 vehicles、departments、drivers、accounts、maintenance、insurance、violations | 管理员资料维护 |
| `manage/dashboard/`、`manage/dashboard/usage.xlsx`、`manage/dashboard/usage.csv` | 仪表盘与导出 |

内存预览进程单独提供体验账号接口。MySQL 启动入口不挂载该接口。两个入口均为本机开发和课程展示设计。
