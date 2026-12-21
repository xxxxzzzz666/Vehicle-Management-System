# 车辆管理系统 · Vehicle Management System

## [🚗 在线体验车辆管理系统 →](https://xxxxzzzz666.github.io/Vehicle-Management-System/)

**免安装，点击角色即可进入。** 建议先选驾驶员，打开「用车申请」体验已获批的第 5 号申请，或「填入六人接送示例」后查车并提交。点击「新标签页体验」切换到部门审批员，从「我的提醒」处理新申请。管理员可查看归还记录和报表。

在线版使用浏览器本地样例，同一浏览器的普通标签页共享数据、独立登录。点击「重置演示」会恢复所有样例并退出这些标签页。请勿输入真实个人信息或常用密码。不同设备之间不共享数据。

**Vue 3 · Django REST Framework · MySQL 8.0**

一套面向单位车队的用车管理系统。驾驶员按人数和时段选车，部门审批员处理本部门申请，管理员跟踪车辆、保养、保险和用车成本。三个角色可以在同一浏览器的不同标签页同时操作。

[在线演示说明](docs/pages.md) · [快速安装](docs/installation.md) · [按角色体验](docs/user-guide.md) · [数据库设计](docs/database-design.md) · [架构与接口](docs/architecture.md) · [验证记录](docs/testing.md)

![管理员工作台，包含查询、申请、提醒、记录、资料与统计入口](docs/images/admin.png)

## 在本地运行

| 场景 | 启动方式 | 数据保存 |
| --- | --- | --- |
| 先看页面和角色菜单 | Windows 双击 [preview.cmd](scripts/preview.cmd)，选择体验角色 | SQLite 内存样例，停止即清空 |
| 验证完整借还车流程 | 按[安装说明](docs/installation.md)初始化独立 MySQL 库，再运行 [start-mysql.cmd](scripts/start-mysql.cmd) | MySQL 持久保存 |

推荐 Windows 11、Python 3.12、Node.js 22.12+ 和 npm。首次安装需要联网下载依赖。两个入口均只监听本机，模拟缴款不会产生真实交易。

## 从一笔申请看三个角色

| 驾驶员选车 | 部门审批员处理申请 |
| --- | --- |
| ![输入出行时间和人数后查看候选车辆](docs/images/recommend.png) | ![核对申请并填写审批意见](docs/images/review.png) |
| **管理员跟踪保单** | **按实际出车次数统计** |
| ![同一辆车的两份保单连续接续](docs/images/insureNew.png) | ![按日期导出 Excel 和 CSV](docs/images/usage.png) |

1. **驾驶员**填写计划时段和 6 人出行需求。系统检查座位、车辆状态和已获批预约，优先推荐满足条件的较小车型。
2. **部门审批员**从提醒进入申请，核对事由、目的地和时间。拒绝时需说明原因，取消请求单独确认。
3. **驾驶员**在获批时段内登记出车，归还时填写里程表读数。管理员可从用车记录核对实际行程，在提醒中处理保养和续保。

申请获批后，车辆仍可能空闲。只有实际登记出车，车辆才变为使用中，统计报表才增加一次出车。详见[完整操作图解](docs/user-guide.md)。

## 代码导航

| 路径 | 内容 |
| --- | --- |
| [frontend/src](frontend/src/) | Vue 工作台、申请表单、个人账号、资料和仪表盘 |
| [backend](backend/) | 权限、审批、用车、违章、提醒与自动测试 |
| [database](database/) | 表结构、样例数据、视图、存储过程、触发器 |
| [scripts](scripts/) | 本地预览、初始化和启动 |
| [docs](docs/) | 安装说明、业务截图、数据关系、接口与测试 |

## 使用范围

这是数据库课程实践项目。截图来自独立测试环境，样例日期、车牌、人员和业务编号仅用于说明流程。仓库不提供真实支付、交管平台办理或托管版后端。请勿提交本地配置、账号密码或数据库备份。

## 许可证

[MIT License](LICENSE) · Copyright © 2026 xxxxzzzz666
