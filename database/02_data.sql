SET NAMES utf8mb4;

SET FOREIGN_KEY_CHECKS=0;

START TRANSACTION;

INSERT INTO `accounts_accountaccess` VALUES (2,1,4),(16,0,0),(17,0,0);

INSERT INTO `applications_cancellation` VALUES (1,'活动取消','已确认','2026-12-16 08:47:08.239809',NULL,'2026-12-16 08:48:17.541795','同意',11),(2,'超时了','已确认','2026-12-16 08:58:38.413923',NULL,'2026-12-16 08:58:51.564859','下次早点',13),(3,'【测试】行程待确认取消','待确认','2026-12-16 09:51:34.569231',NULL,NULL,'',18);

INSERT INTO `auth_permission` VALUES (1,'Can add log entry',1,'add_logentry'),(2,'Can change log entry',1,'change_logentry'),(3,'Can delete log entry',1,'delete_logentry'),(4,'Can view log entry',1,'view_logentry'),(5,'Can add permission',2,'add_permission'),(6,'Can change permission',2,'change_permission'),(7,'Can delete permission',2,'delete_permission'),(8,'Can view permission',2,'view_permission'),(9,'Can add group',3,'add_group'),(10,'Can change group',3,'change_group'),(11,'Can delete group',3,'delete_group'),(12,'Can view group',3,'view_group'),(13,'Can add user',4,'add_user'),(14,'Can change user',4,'change_user'),(15,'Can delete user',4,'delete_user'),(16,'Can view user',4,'view_user'),(17,'Can add content type',5,'add_contenttype'),(18,'Can change content type',5,'change_contenttype'),(19,'Can delete content type',5,'delete_contenttype'),(20,'Can view content type',5,'view_contenttype'),(21,'Can add session',6,'add_session'),(22,'Can change session',6,'change_session'),(23,'Can delete session',6,'delete_session'),(24,'Can view session',6,'view_session'),(25,'Can add 用车申请',7,'add_useapplication'),(26,'Can change 用车申请',7,'change_useapplication'),(27,'Can delete 用车申请',7,'delete_useapplication'),(28,'Can view 用车申请',7,'view_useapplication'),(29,'Can add cancellation',8,'add_cancellation'),(30,'Can change cancellation',8,'change_cancellation'),(31,'Can delete cancellation',8,'delete_cancellation'),(32,'Can view cancellation',8,'view_cancellation'),(33,'Can add 部门',9,'add_department'),(34,'Can change 部门',9,'change_department'),(35,'Can delete 部门',9,'delete_department'),(36,'Can view 部门',9,'view_department'),(37,'Can add account access',10,'add_accountaccess'),(38,'Can change account access',10,'change_accountaccess'),(39,'Can delete account access',10,'delete_accountaccess'),(40,'Can view account access',10,'view_accountaccess'),(41,'Can add 系统用户',11,'add_sysuser'),(42,'Can change 系统用户',11,'change_sysuser'),(43,'Can delete 系统用户',11,'delete_sysuser'),(44,'Can view 系统用户',11,'view_sysuser');

INSERT INTO `department` VALUES (1,'行政管理部','张建国','000-00000000',11),(2,'教学管理部','李明','000-00000000',12),(3,'后勤保障部','王强','000-00000000',13),(4,'科研管理部','刘芳','000-00000000',14),(5,'财务管理部','陈静','000-00000000',15),(6,'【测试】车队运营部','测试主管',NULL,16);

INSERT INTO `django_content_type` VALUES (10,'accounts','accountaccess'),(9,'accounts','department'),(11,'accounts','sysuser'),(1,'admin','logentry'),(8,'applications','cancellation'),(7,'applications','useapplication'),(3,'auth','group'),(2,'auth','permission'),(4,'auth','user'),(5,'contenttypes','contenttype'),(6,'sessions','session');

INSERT INTO `django_migrations` VALUES (1,'contenttypes','0001_initial','2026-12-15 15:29:09.823539'),(2,'auth','0001_initial','2026-12-15 15:29:10.386510'),(3,'admin','0001_initial','2026-12-15 15:29:10.579738'),(4,'admin','0002_logentry_remove_auto_add','2026-12-15 15:29:10.586921'),(5,'admin','0003_logentry_add_action_flag_choices','2026-12-15 15:29:10.615791'),(6,'applications','0001_initial','2026-12-15 15:29:10.727840'),(7,'contenttypes','0002_remove_content_type_name','2026-12-15 15:29:10.855215'),(8,'auth','0002_alter_permission_name_max_length','2026-12-15 15:29:10.907438'),(9,'auth','0003_alter_user_email_max_length','2026-12-15 15:29:10.926803'),(10,'auth','0004_alter_user_username_opts','2026-12-15 15:29:10.935807'),(11,'auth','0005_alter_user_last_login_null','2026-12-15 15:29:10.985928'),(12,'auth','0006_require_contenttypes_0002','2026-12-15 15:29:10.987926'),(13,'auth','0007_alter_validators_add_error_messages','2026-12-15 15:29:10.995436'),(14,'auth','0008_alter_user_username_max_length','2026-12-15 15:29:11.058128'),(15,'auth','0009_alter_user_last_name_max_length','2026-12-15 15:29:11.118522'),(16,'auth','0010_alter_group_name_max_length','2026-12-15 15:29:11.134306'),(17,'auth','0011_update_proxy_permissions','2026-12-15 15:29:11.140739'),(18,'auth','0012_alter_user_first_name_max_length','2026-12-15 15:29:11.212969'),(19,'sessions','0001_initial','2026-12-15 15:29:11.240251'),(20,'accounts','0001_initial','2026-12-15 16:39:02.638287'),(21,'accounts','0002_accountprofile','2026-12-15 22:07:15.091537');

INSERT INTO `insurance` VALUES (1,1,'中国人民保险','交强险','TEST-PICC-001','2026-01-01','2026-12-31',950.00),(2,2,'中国平安保险','商业险','TEST-PA-002','2026-02-01','2027-01-31',3500.00),(3,3,'中国太平洋保险','商业险','TEST-CPIC-003','2026-03-01','2027-02-28',3800.00),(4,4,'中国人民保险','交强险','TEST-PICC-004','2026-01-01','2026-12-31',1100.00),(5,5,'中国平安保险','商业险','TEST-PA-005','2026-05-01','2027-04-30',3200.00),(6,6,'中国人民保险','交强险','TEST-PICC-006','2026-06-01','2027-05-31',950.00),(7,7,'中国太平洋保险','新能源车险','TEST-CPIC-007','2026-07-01','2027-06-30',4200.00),(8,8,'中国平安保险','新能源车险','TEST-PA-008','2026-08-01','2027-07-31',4800.00),(9,9,'中国人民保险','商业险','TEST-PICC-009','2026-09-01','2027-08-31',3600.00),(10,10,'中国太平洋保险','商业险','TEST-CPIC-010','2026-10-01','2027-09-30',3400.00),(11,11,'测试保险公司','【测试】车险','TEST-FLEET-001','2026-11-06','2027-01-03',2500.00),(12,12,'测试保险公司','【测试】车险','TEST-FLEET-002','2026-11-06','2027-11-06',2500.00),(13,1,'中国人民保险','交强险','22222222','2027-01-01','2028-01-16',5000.00);

INSERT INTO `maintenance` VALUES (1,1,'常规保养','2026-09-10','更换机油及机滤','武汉大众维修中心',680.00,30000.0,40000.0),(2,2,'轮胎更换','2026-10-15','更换前轮轮胎','武汉丰田维修中心',1500.00,45000.0,55000.0),(3,3,'常规保养','2026-10-20','检查发动机及制动系统','武汉别克维修中心',850.00,20000.0,30000.0),(4,4,'故障维修','2026-12-06','发动机故障维修','武汉汽车维修中心',3200.00,73500.0,80000.0),(5,5,'常规保养','2026-11-15','更换机油','武汉本田维修中心',580.00,12000.0,22000.0),(6,7,'电池检测','2026-11-20','动力电池健康检测','比亚迪汽车服务中心',300.00,15000.0,25000.0),(7,11,'【测试】常规检查','2026-12-08','【测试】检查胎压及车灯','测试服务中心',180.00,1100.0,6100.0),(8,12,'【测试】常规检查','2026-12-08','【测试】检查胎压及车灯','测试服务中心',180.00,1100.0,6100.0);

INSERT INTO `useapplication` VALUES (1,2,1,1,1,'参加校外会议','武汉市洪山区','2026-12-01 08:00:00','2026-12-01 17:00:00','已通过','2026-11-28 09:00:00','2026-11-28 10:00:00',NULL),(2,3,1,2,2,'教学交流','武汉市武昌区','2026-12-02 09:00:00','2026-12-02 16:00:00','已通过','2026-11-29 09:00:00','2026-11-29 10:00:00',NULL),(3,5,1,3,3,'设备运输','武汉市江夏区','2026-12-08 08:30:00','2026-12-08 17:00:00','已通过','2026-12-06 08:00:00','2026-12-06 09:00:00',NULL),(4,8,1,4,5,'科研项目调研','东湖高新区','2026-12-03 08:00:00','2026-12-03 18:00:00','已通过','2026-12-01 08:00:00','2026-12-01 09:00:00',NULL),(5,10,NULL,5,7,'财务资料运输','武汉市汉阳区','2026-12-12 09:00:00','2026-12-12 15:00:00','待审批','2026-12-08 09:00:00',NULL,NULL),(6,4,1,2,8,'教学设备采购','武汉市江岸区','2026-12-04 08:00:00','2026-12-04 16:00:00','已拒绝','2026-12-02 09:00:00','2026-12-02 10:00:00',NULL),(7,6,NULL,3,9,'后勤物资采购','武汉市硚口区','2026-12-15 08:00:00','2026-12-15 17:00:00','待审批','2026-12-07 09:00:00',NULL,NULL),(8,9,1,4,10,'科研合作交流','武汉市洪山区','2026-12-05 09:00:00','2026-12-05 17:00:00','已通过','2026-12-03 10:00:00','2026-12-03 11:00:00',NULL),(9,7,NULL,3,1,'日常公务出行','武汉市青山区','2026-12-16 08:00:00','2026-12-16 12:00:00','已取消','2026-12-07 09:00:00',NULL,NULL),(10,2,11,1,2,'接待来访人员','武汉天河机场','2026-12-18 09:00:00','2026-12-18 18:00:00','已拒绝','2026-12-08 10:00:00','2026-12-15 22:21:32','拒绝'),(11,2,11,1,9,'活动出差','北京','2026-12-19 22:10:00','2026-12-20 22:10:00','已取消','2026-12-15 22:11:22','2026-12-15 22:21:26','同意'),(12,2,11,1,9,'团建','珠海','2026-12-26 08:00:00','2026-12-27 23:59:00','已通过','2026-12-16 08:46:09','2026-12-16 08:46:40','同意'),(13,2,NULL,1,8,'开会','武汉理工大学','2026-12-16 08:57:00','2026-12-17 08:55:00','已取消','2026-12-16 08:56:45',NULL,NULL),(14,2,11,1,1,'签合同','广州','2026-12-16 09:00:00','2026-12-17 08:58:00','已通过','2026-12-16 08:59:22','2026-12-16 08:59:35',NULL),(15,11,16,6,11,'【测试】园区短途接驳','测试园区','2026-12-13 09:51:34','2026-12-13 12:51:34','已通过','2026-12-12 09:51:34','2026-12-13 07:51:34','【测试】同意安排'),(16,11,NULL,6,11,'【测试】部门外出申请','测试园区','2026-12-18 09:51:34','2026-12-18 11:51:34','待审批','2026-12-16 09:51:34',NULL,NULL),(17,11,16,6,12,'【测试】园区短途接驳','测试园区','2026-12-12 09:51:34','2026-12-12 12:51:34','已通过','2026-12-11 09:51:34','2026-12-12 07:51:34','【测试】同意安排'),(18,11,NULL,6,12,'【测试】部门外出申请','测试园区','2026-12-19 09:51:34','2026-12-19 11:51:34','待审批','2026-12-16 09:51:34',NULL,NULL),(19,2,11,1,9,'出差','北京','2026-12-19 10:36:00','2026-12-20 10:36:00','已通过','2026-12-16 10:37:00','2026-12-16 10:37:27',NULL);

INSERT INTO `vehicle` VALUES (1,'鄂A12345','小米','SU7','纯电轿车','2022-03-15',5,32600.0,'空闲'),(2,'鄂A23456','宝马','X5','SUV','2021-06-20',5,48600.0,'空闲'),(3,'鄂A34567','极氪','009 七座版','纯电 MPV','2023-01-10',7,21800.0,'使用中'),(4,'鄂A45678','奔驰','威霆 九座版','商务 MPV','2020-09-12',9,73500.0,'维修中'),(5,'鄂A56789','小米','YU7','纯电 SUV','2024-02-18',5,12500.0,'空闲'),(6,'鄂A67890','宝马','X3','SUV','2022-11-05',5,29600.0,'停用'),(7,'鄂A13579','问界','M9 五座版','SUV','2024-06-12',5,15600.0,'空闲'),(8,'鄂A24680','理想','L6','增程 SUV','2025-01-18',5,8200.0,'空闲'),(9,'鄂A36912','小米','澎程 N90 Max','增程 SUV','2021-07-10',7,52600.0,'空闲'),(10,'鄂A25814','极氪','7X','纯电 SUV','2023-08-15',5,24800.0,'空闲'),(11,'鄂A601X9','理想','L9 六座版','增程 SUV','2026-09-17',6,1200.0,'空闲'),(12,'鄂A602X9','小鹏','X9 七座版','纯电 MPV','2026-09-17',7,1200.0,'空闲');

INSERT INTO `vehicleuse` VALUES (1,2,1,1,'2026-12-01 08:10:00','2026-12-01 16:50:00',32400.0,32500.0,'正常归还'),(2,3,2,2,'2026-12-02 09:05:00','2026-12-02 15:50:00',48520.0,48600.0,'教学交流完成'),(3,5,3,3,'2026-12-08 08:35:00',NULL,21800.0,NULL,'车辆使用中'),(4,8,4,5,'2026-12-03 08:10:00','2026-12-03 17:30:00',12420.0,12500.0,'科研调研完成'),(5,9,8,10,'2026-12-05 09:10:00','2026-12-05 16:40:00',24730.0,24800.0,'正常归还'),(6,2,14,1,'2026-12-16 09:10:42','2026-12-16 10:38:22',32500.0,32600.0,NULL),(7,11,15,11,'2026-12-13 09:51:34','2026-12-13 11:51:34',1170.0,1200.0,'【测试】正常归还'),(8,11,17,12,'2026-12-12 09:51:34','2026-12-12 11:51:34',1170.0,1200.0,'【测试】正常归还');

INSERT INTO `violation` VALUES (1,2,1,'2026-09-15 10:30:00','武汉市珞喻路',200.00,'已处理','2026-09-18','违反交通信号灯'),(2,3,2,'2026-10-12 14:20:00','武汉市中南路',100.00,'未处理',NULL,'违规停车'),(3,5,3,'2026-10-20 11:00:00','武汉市民族大道',200.00,'处理中',NULL,'超速行驶'),(4,6,4,'2026-11-02 09:30:00','武汉市江夏大道',100.00,'已处理','2026-11-05','违规停车'),(5,8,5,'2026-11-15 15:00:00','武汉市雄楚大道',200.00,'未处理',NULL,'违反禁令标志'),(6,9,10,'2026-12-01 08:30:00','武汉市光谷大道',100.00,'未处理',NULL,'违规变道'),(7,2,1,'2026-12-15 22:54:20','本机功能验收（模拟）',100.00,'已处理','2026-12-15','【测试】违章办理验收'),(8,11,11,'2026-12-13 10:11:34','测试园区',100.00,'未处理',NULL,'【测试】测试违章'),(9,11,12,'2026-12-12 10:11:34','测试园区',100.00,'未处理',NULL,'【测试】测试违章');

INSERT INTO driver (DriverID,DepartmentID,Name,Gender,LicenseNo,LicenseType) VALUES (1,1,'赵建华','男','PACKAGE-00001','C1');

INSERT INTO driver (DriverID,DepartmentID,Name,Gender,LicenseNo,LicenseType) VALUES (2,1,'钱志强','男','PACKAGE-00002','B1');

INSERT INTO driver (DriverID,DepartmentID,Name,Gender,LicenseNo,LicenseType) VALUES (3,2,'孙明','男','PACKAGE-00003','C1');

INSERT INTO driver (DriverID,DepartmentID,Name,Gender,LicenseNo,LicenseType) VALUES (4,2,'李晓婷','女','PACKAGE-00004','C1');

INSERT INTO driver (DriverID,DepartmentID,Name,Gender,LicenseNo,LicenseType) VALUES (5,3,'周伟','男','PACKAGE-00005','B2');

INSERT INTO driver (DriverID,DepartmentID,Name,Gender,LicenseNo,LicenseType) VALUES (6,3,'吴刚','男','PACKAGE-00006','B1');

INSERT INTO driver (DriverID,DepartmentID,Name,Gender,LicenseNo,LicenseType) VALUES (7,3,'郑凯','男','PACKAGE-00007','C1');

INSERT INTO driver (DriverID,DepartmentID,Name,Gender,LicenseNo,LicenseType) VALUES (8,4,'王丽','女','PACKAGE-00008','C1');

INSERT INTO driver (DriverID,DepartmentID,Name,Gender,LicenseNo,LicenseType) VALUES (9,4,'陈浩','男','PACKAGE-00009','C1');

INSERT INTO driver (DriverID,DepartmentID,Name,Gender,LicenseNo,LicenseType) VALUES (10,5,'刘洋','男','PACKAGE-00010','C1');

INSERT INTO driver (DriverID,DepartmentID,Name,Gender,LicenseNo,LicenseType) VALUES (11,6,'【测试】驾驶员',NULL,'PACKAGE-00011','C1');

INSERT INTO sysuser (UserID,DriverID,UserName,PasswordHash,Role) VALUES (1,NULL,'admin','!','管理员');

INSERT INTO sysuser (UserID,DriverID,UserName,PasswordHash,Role) VALUES (2,2,'qian','!','驾驶员');

INSERT INTO sysuser (UserID,DriverID,UserName,PasswordHash,Role) VALUES (3,3,'sun','!','驾驶员');

INSERT INTO sysuser (UserID,DriverID,UserName,PasswordHash,Role) VALUES (4,4,'li','!','驾驶员');

INSERT INTO sysuser (UserID,DriverID,UserName,PasswordHash,Role) VALUES (5,5,'zhou','!','驾驶员');

INSERT INTO sysuser (UserID,DriverID,UserName,PasswordHash,Role) VALUES (6,6,'wu','!','驾驶员');

INSERT INTO sysuser (UserID,DriverID,UserName,PasswordHash,Role) VALUES (7,7,'zheng','!','驾驶员');

INSERT INTO sysuser (UserID,DriverID,UserName,PasswordHash,Role) VALUES (8,8,'wang','!','驾驶员');

INSERT INTO sysuser (UserID,DriverID,UserName,PasswordHash,Role) VALUES (9,9,'chen','!','驾驶员');

INSERT INTO sysuser (UserID,DriverID,UserName,PasswordHash,Role) VALUES (10,10,'liu','!','驾驶员');

INSERT INTO sysuser (UserID,DriverID,UserName,PasswordHash,Role) VALUES (11,NULL,'dept-review-01','!','部门审批人员');

INSERT INTO sysuser (UserID,DriverID,UserName,PasswordHash,Role) VALUES (12,NULL,'dept-review-02','!','部门审批人员');

INSERT INTO sysuser (UserID,DriverID,UserName,PasswordHash,Role) VALUES (13,NULL,'dept-review-03','!','部门审批人员');

INSERT INTO sysuser (UserID,DriverID,UserName,PasswordHash,Role) VALUES (14,NULL,'dept-review-04','!','部门审批人员');

INSERT INTO sysuser (UserID,DriverID,UserName,PasswordHash,Role) VALUES (15,NULL,'dept-review-05','!','部门审批人员');

INSERT INTO sysuser (UserID,DriverID,UserName,PasswordHash,Role) VALUES (16,NULL,'test_fleet_approver','!','部门审批人员');

INSERT INTO sysuser (UserID,DriverID,UserName,PasswordHash,Role) VALUES (17,11,'test_fleet_driver','!','驾驶员');

INSERT INTO violation (DriverID, VehicleID, ViolationTime, Location, ViolationType, FineAmount, HandleStatus) VALUES (2,1,NOW() - INTERVAL 1 DAY,'园区东门','【测试】违规停车',100,'未处理');

COMMIT;

SET FOREIGN_KEY_CHECKS=1;
