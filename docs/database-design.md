# 数据库设计

[首页](../README.md) · [初始化](installation.md)

MySQL 8.0 示例库包含 22 张表、9 个视图、4 个存储过程和 2 个触发器。数据库由 [初始化脚本](../scripts/init_db.py) 创建。SQL 文件不指定库名，请使用脚本按顺序运行。

```mermaid
erDiagram
    department ||--o{ driver : employs
    driver o|--o| sysuser : binds
    sysuser o|--o{ department : reviews
    driver ||--o{ useapplication : requests
    department ||--o{ useapplication : receives
    vehicle o|--o{ useapplication : reserves
    useapplication ||--o{ applications_cancellation : tracks
    useapplication o|--o{ vehicleuse : links
    vehicle ||--o{ vehicleuse : logs
    driver ||--o{ vehicleuse : drives
    vehicle ||--o{ maintenance : services
    vehicle ||--o{ insurance : covers
    vehicle ||--o{ violation : records
    driver o|--o{ violation : relates
```

## 表与约束

| 表 | 作用 |
| --- | --- |
| `vehicle` | 车辆档案。以 VehicleID 关联，PlateNo 唯一，车型信息只在车辆档案维护 |
| `driver`、`department`、`sysuser` | 驾驶员、所属部门、登录账号和部门审批人。驾驶员与账号最多一对一 |
| `useapplication`、`vehicleuse` | 分别保存预约和实际行程。审批通过不等于已经出车 |
| `maintenance`、`insurance`、`violation` | 同车多份档案，保单编号唯一，违章可关联驾驶员 |
| `accounts_accountaccess`、`accounts_accountprofile` | 账号访问状态及个人补充资料 |
| `applications_cancellation` | 取消理由、处理状态和审批意见，保留原申请 |
| 其余 10 张框架表 | Django 认证、权限、会话、日志、内容类型及迁移历史 |

[表结构](../database/01_create.sql) · [样例数据](../database/02_data.sql)

## 查询与联动

[视图](../database/03_views.sql)中，`v_vehicle_info`、`v_driver_info`、`v_department_driver` 提供基础信息，`v_application_details` 和 `v_vehicle_use_details` 对照计划与实际。保险、维修、违章分别使用 `v_insurance_details`、`v_maintenance_details`、`v_violation_details`，`v_vehicle_statistics` 汇总车辆使用情况。

在已选中的示例库中，可执行以下[存储过程](../database/04_procedures.sql)核对结果。

```sql
CALL p_query_vehicle_by_status('空闲');
CALL p_query_driver_by_department(1);
CALL p_query_application_by_status('已通过');
CALL p_query_vehicle_statistics();
```

[触发器](../database/05_triggers.sql)在新增未归还记录后把可用车辆标记为使用中。更新行程时保留维修中、停用状态，其他已归还车辆恢复空闲。累计里程取原读数和结束读数的较大值。应用层另行校验出车时段、归属和里程。
