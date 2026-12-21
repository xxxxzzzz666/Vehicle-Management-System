SET NAMES utf8mb4;

SET FOREIGN_KEY_CHECKS=0;

CREATE TABLE `accounts_accountaccess` (
  `account_id` int NOT NULL,
  `enabled` tinyint(1) NOT NULL,
  `revision` int unsigned NOT NULL,
  PRIMARY KEY (`account_id`),
  CONSTRAINT `accounts_accountaccess_account_id_5aabae14_fk_sysuser_UserID` FOREIGN KEY (`account_id`) REFERENCES `sysuser` (`UserID`),
  CONSTRAINT `accounts_accountaccess_chk_1` CHECK ((`revision` >= 0))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `accounts_accountprofile` (
  `account_id` int NOT NULL,
  `name` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `gender` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL,
  `phone` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `email` varchar(254) COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`account_id`),
  CONSTRAINT `accounts_accountprofile_account_id_5590dd55_fk_sysuser_UserID` FOREIGN KEY (`account_id`) REFERENCES `sysuser` (`UserID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `applications_cancellation` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `reason` varchar(500) COLLATE utf8mb4_unicode_ci NOT NULL,
  `status` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `requested_at` datetime(6) NOT NULL,
  `reviewer` int unsigned DEFAULT NULL,
  `resolved_at` datetime(6) DEFAULT NULL,
  `comment` varchar(500) COLLATE utf8mb4_unicode_ci NOT NULL,
  `application_id` int NOT NULL,
  PRIMARY KEY (`id`),
  KEY `applications_cancell_application_id_0dc04bf6_fk_useapplic` (`application_id`),
  CONSTRAINT `applications_cancell_application_id_0dc04bf6_fk_useapplic` FOREIGN KEY (`application_id`) REFERENCES `useapplication` (`ApplicationID`),
  CONSTRAINT `applications_cancellation_chk_1` CHECK ((`reviewer` >= 0))
) ENGINE=InnoDB AUTO_INCREMENT=4 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `auth_group` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(150) COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `name` (`name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `auth_group_permissions` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `group_id` int NOT NULL,
  `permission_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_group_permissions_group_id_permission_id_0cd325b0_uniq` (`group_id`,`permission_id`),
  KEY `auth_group_permissio_permission_id_84c5c92e_fk_auth_perm` (`permission_id`),
  CONSTRAINT `auth_group_permissio_permission_id_84c5c92e_fk_auth_perm` FOREIGN KEY (`permission_id`) REFERENCES `auth_permission` (`id`),
  CONSTRAINT `auth_group_permissions_group_id_b120cbf9_fk_auth_group_id` FOREIGN KEY (`group_id`) REFERENCES `auth_group` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `auth_permission` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `content_type_id` int NOT NULL,
  `codename` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_permission_content_type_id_codename_01ab375a_uniq` (`content_type_id`,`codename`),
  CONSTRAINT `auth_permission_content_type_id_2f476e4b_fk_django_co` FOREIGN KEY (`content_type_id`) REFERENCES `django_content_type` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=45 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `auth_user` (
  `id` int NOT NULL AUTO_INCREMENT,
  `password` varchar(128) COLLATE utf8mb4_unicode_ci NOT NULL,
  `last_login` datetime(6) DEFAULT NULL,
  `is_superuser` tinyint(1) NOT NULL,
  `username` varchar(150) COLLATE utf8mb4_unicode_ci NOT NULL,
  `first_name` varchar(150) COLLATE utf8mb4_unicode_ci NOT NULL,
  `last_name` varchar(150) COLLATE utf8mb4_unicode_ci NOT NULL,
  `email` varchar(254) COLLATE utf8mb4_unicode_ci NOT NULL,
  `is_staff` tinyint(1) NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `date_joined` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `username` (`username`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `auth_user_groups` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `user_id` int NOT NULL,
  `group_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_user_groups_user_id_group_id_94350c0c_uniq` (`user_id`,`group_id`),
  KEY `auth_user_groups_group_id_97559544_fk_auth_group_id` (`group_id`),
  CONSTRAINT `auth_user_groups_group_id_97559544_fk_auth_group_id` FOREIGN KEY (`group_id`) REFERENCES `auth_group` (`id`),
  CONSTRAINT `auth_user_groups_user_id_6a12ed8b_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `auth_user_user_permissions` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `user_id` int NOT NULL,
  `permission_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_user_user_permissions_user_id_permission_id_14a6b632_uniq` (`user_id`,`permission_id`),
  KEY `auth_user_user_permi_permission_id_1fbb5f2c_fk_auth_perm` (`permission_id`),
  CONSTRAINT `auth_user_user_permi_permission_id_1fbb5f2c_fk_auth_perm` FOREIGN KEY (`permission_id`) REFERENCES `auth_permission` (`id`),
  CONSTRAINT `auth_user_user_permissions_user_id_a95ead1b_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `department` (
  `DepartmentID` int NOT NULL AUTO_INCREMENT,
  `DepartmentName` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `Manager` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `DepartmentPhone` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `ApproverUserID` int DEFAULT NULL,
  PRIMARY KEY (`DepartmentID`),
  UNIQUE KEY `UK_Department_Name` (`DepartmentName`),
  KEY `IX_Department_ApproverUserID` (`ApproverUserID`),
  CONSTRAINT `FK_Department_ApproverUser` FOREIGN KEY (`ApproverUserID`) REFERENCES `sysuser` (`UserID`) ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB AUTO_INCREMENT=7 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `django_admin_log` (
  `id` int NOT NULL AUTO_INCREMENT,
  `action_time` datetime(6) NOT NULL,
  `object_id` longtext COLLATE utf8mb4_unicode_ci,
  `object_repr` varchar(200) COLLATE utf8mb4_unicode_ci NOT NULL,
  `action_flag` smallint unsigned NOT NULL,
  `change_message` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `content_type_id` int DEFAULT NULL,
  `user_id` int NOT NULL,
  PRIMARY KEY (`id`),
  KEY `django_admin_log_content_type_id_c4bce8eb_fk_django_co` (`content_type_id`),
  KEY `django_admin_log_user_id_c564eba6_fk_auth_user_id` (`user_id`),
  CONSTRAINT `django_admin_log_content_type_id_c4bce8eb_fk_django_co` FOREIGN KEY (`content_type_id`) REFERENCES `django_content_type` (`id`),
  CONSTRAINT `django_admin_log_user_id_c564eba6_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`),
  CONSTRAINT `django_admin_log_chk_1` CHECK ((`action_flag` >= 0))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `django_content_type` (
  `id` int NOT NULL AUTO_INCREMENT,
  `app_label` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `model` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `django_content_type_app_label_model_76bd3d3b_uniq` (`app_label`,`model`)
) ENGINE=InnoDB AUTO_INCREMENT=12 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `django_migrations` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `app` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `name` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `applied` datetime(6) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=22 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `django_session` (
  `session_key` varchar(40) COLLATE utf8mb4_unicode_ci NOT NULL,
  `session_data` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `expire_date` datetime(6) NOT NULL,
  PRIMARY KEY (`session_key`),
  KEY `django_session_expire_date_a5c62663` (`expire_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `driver` (
  `DriverID` int NOT NULL AUTO_INCREMENT,
  `DepartmentID` int NOT NULL,
  `Name` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `Gender` varchar(10) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `DriverPhone` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `LicenseNo` varchar(30) COLLATE utf8mb4_unicode_ci NOT NULL,
  `LicenseType` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  PRIMARY KEY (`DriverID`),
  UNIQUE KEY `UK_Driver_LicenseNo` (`LicenseNo`),
  KEY `FK_R_Department_Driver` (`DepartmentID`),
  CONSTRAINT `FK_R_Department_Driver` FOREIGN KEY (`DepartmentID`) REFERENCES `department` (`DepartmentID`) ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB AUTO_INCREMENT=12 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `insurance` (
  `InsuranceID` int NOT NULL AUTO_INCREMENT,
  `VehicleID` int NOT NULL,
  `Company` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `InsuranceType` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `PolicyNo` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `StartDate` date NOT NULL,
  `EndDate` date NOT NULL,
  `Premium` decimal(10,2) NOT NULL,
  PRIMARY KEY (`InsuranceID`),
  UNIQUE KEY `UK_Insurance_PolicyNo` (`PolicyNo`),
  KEY `FK_R_Vehicle_Insurance` (`VehicleID`),
  CONSTRAINT `FK_R_Vehicle_Insurance` FOREIGN KEY (`VehicleID`) REFERENCES `vehicle` (`VehicleID`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `CK_Insurance_Date` CHECK ((`EndDate` >= `StartDate`)),
  CONSTRAINT `CK_Insurance_Premium` CHECK ((`Premium` >= 0))
) ENGINE=InnoDB AUTO_INCREMENT=14 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `maintenance` (
  `MaintenanceID` int NOT NULL AUTO_INCREMENT,
  `VehicleID` int NOT NULL,
  `MaintenanceType` varchar(30) COLLATE utf8mb4_unicode_ci NOT NULL,
  `MaintenanceDate` date NOT NULL,
  `Description` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `Vendor` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `Cost` decimal(10,2) NOT NULL DEFAULT '0.00',
  `MileageAtService` decimal(10,1) DEFAULT NULL,
  `NextServiceMileage` decimal(10,1) DEFAULT NULL,
  PRIMARY KEY (`MaintenanceID`),
  KEY `FK_R_Vehicle_Maintenance` (`VehicleID`),
  CONSTRAINT `FK_R_Vehicle_Maintenance` FOREIGN KEY (`VehicleID`) REFERENCES `vehicle` (`VehicleID`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `CK_Maintenance_Cost` CHECK ((`Cost` >= 0)),
  CONSTRAINT `CK_Maintenance_Mileage` CHECK (((`MileageAtService` >= 0) and (`NextServiceMileage` >= 0)))
) ENGINE=InnoDB AUTO_INCREMENT=9 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `sysuser` (
  `UserID` int NOT NULL AUTO_INCREMENT,
  `DriverID` int DEFAULT NULL,
  `UserName` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `PasswordHash` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `Role` varchar(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '驾驶员',
  PRIMARY KEY (`UserID`),
  UNIQUE KEY `UK_SysUser_UserName` (`UserName`),
  UNIQUE KEY `UK_SysUser_DriverID` (`DriverID`),
  CONSTRAINT `FK_关联系统用户` FOREIGN KEY (`DriverID`) REFERENCES `driver` (`DriverID`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `CK_SysUser_Role` CHECK ((`Role` in (_utf8mb4'管理员',_utf8mb4'部门审批人员',_utf8mb4'驾驶员'))),
  CONSTRAINT `CK_SysUser_Role_Driver` CHECK ((((`Role` = _utf8mb4'驾驶员') and (`DriverID` is not null)) or ((`Role` in (_utf8mb4'管理员',_utf8mb4'部门审批人员')) and (`DriverID` is null))))
) ENGINE=InnoDB AUTO_INCREMENT=18 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `useapplication` (
  `ApplicationID` int NOT NULL AUTO_INCREMENT,
  `DriverID` int NOT NULL,
  `UserID` int DEFAULT NULL,
  `DepartmentID` int NOT NULL,
  `VehicleID` int NOT NULL,
  `Purpose` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `Destination` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `PlanStart` datetime NOT NULL,
  `PlanEnd` datetime NOT NULL,
  `ApplyStatus` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '待审批',
  `ApplyTime` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `ApprovalTime` datetime DEFAULT NULL,
  `ApprovalComment` varchar(500) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  PRIMARY KEY (`ApplicationID`),
  KEY `FK_R_Department_Application` (`DepartmentID`),
  KEY `FK_R_Driver_Application` (`DriverID`),
  KEY `FK_R_SysUser_Application` (`UserID`),
  KEY `FK_R_Vehicle_Application` (`VehicleID`),
  CONSTRAINT `FK_R_Department_Application` FOREIGN KEY (`DepartmentID`) REFERENCES `department` (`DepartmentID`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `FK_R_Driver_Application` FOREIGN KEY (`DriverID`) REFERENCES `driver` (`DriverID`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `FK_R_SysUser_Application` FOREIGN KEY (`UserID`) REFERENCES `sysuser` (`UserID`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `FK_R_Vehicle_Application` FOREIGN KEY (`VehicleID`) REFERENCES `vehicle` (`VehicleID`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `CK_Application_Status` CHECK ((`ApplyStatus` in (_utf8mb4'待审批',_utf8mb4'已通过',_utf8mb4'已拒绝',_utf8mb4'已取消'))),
  CONSTRAINT `CK_Application_Time` CHECK ((`PlanEnd` > `PlanStart`))
) ENGINE=InnoDB AUTO_INCREMENT=20 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `vehicle` (
  `VehicleID` int NOT NULL AUTO_INCREMENT,
  `PlateNo` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `Brand` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `Model` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `VehicleType` varchar(30) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `PurchaseDate` date DEFAULT NULL,
  `SeatCount` int DEFAULT NULL,
  `CurrentMileage` decimal(10,1) NOT NULL DEFAULT '0.0',
  `Status` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '空闲',
  PRIMARY KEY (`VehicleID`),
  UNIQUE KEY `UK_Vehicle_PlateNo` (`PlateNo`),
  CONSTRAINT `CK_Vehicle_Mileage` CHECK ((`CurrentMileage` >= 0)),
  CONSTRAINT `CK_Vehicle_SeatCount` CHECK ((`SeatCount` > 0)),
  CONSTRAINT `CK_Vehicle_Status` CHECK ((`Status` in (_utf8mb4'空闲',_utf8mb4'使用中',_utf8mb4'维修中',_utf8mb4'停用')))
) ENGINE=InnoDB AUTO_INCREMENT=14 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `vehicleuse` (
  `UseID` int NOT NULL AUTO_INCREMENT,
  `DriverID` int NOT NULL,
  `ApplicationID` int DEFAULT NULL,
  `VehicleID` int NOT NULL,
  `ActualStart` datetime NOT NULL,
  `ActualEnd` datetime DEFAULT NULL,
  `StartMileage` decimal(10,1) NOT NULL,
  `EndMileage` decimal(10,1) DEFAULT NULL,
  `UseRemark` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  PRIMARY KEY (`UseID`),
  KEY `FK_R_Application_VehicleUse` (`ApplicationID`),
  KEY `FK_R_Driver_VehicleUse` (`DriverID`),
  KEY `FK_R_Vehicle_VehicleUse` (`VehicleID`),
  CONSTRAINT `FK_R_Application_VehicleUse` FOREIGN KEY (`ApplicationID`) REFERENCES `useapplication` (`ApplicationID`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `FK_R_Driver_VehicleUse` FOREIGN KEY (`DriverID`) REFERENCES `driver` (`DriverID`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `FK_R_Vehicle_VehicleUse` FOREIGN KEY (`VehicleID`) REFERENCES `vehicle` (`VehicleID`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `CK_VehicleUse_Mileage` CHECK (((`StartMileage` >= 0) and ((`EndMileage` is null) or (`EndMileage` >= `StartMileage`)))),
  CONSTRAINT `CK_VehicleUse_Time` CHECK (((`ActualEnd` is null) or (`ActualEnd` >= `ActualStart`)))
) ENGINE=InnoDB AUTO_INCREMENT=9 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `violation` (
  `ViolationID` int NOT NULL AUTO_INCREMENT,
  `DriverID` int DEFAULT NULL,
  `VehicleID` int NOT NULL,
  `ViolationTime` datetime NOT NULL,
  `Location` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `FineAmount` decimal(10,2) NOT NULL DEFAULT '0.00',
  `HandleStatus` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '未处理',
  `HandleDate` date DEFAULT NULL,
  `ViolationType` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  PRIMARY KEY (`ViolationID`),
  KEY `FK_R_Driver_Violation` (`DriverID`),
  KEY `FK_R_Vehicle_Violation` (`VehicleID`),
  CONSTRAINT `FK_R_Driver_Violation` FOREIGN KEY (`DriverID`) REFERENCES `driver` (`DriverID`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `FK_R_Vehicle_Violation` FOREIGN KEY (`VehicleID`) REFERENCES `vehicle` (`VehicleID`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `CK_Violation_Fine` CHECK ((`FineAmount` >= 0)),
  CONSTRAINT `CK_Violation_Status` CHECK ((`HandleStatus` in (_utf8mb4'未处理',_utf8mb4'处理中',_utf8mb4'已处理')))
) ENGINE=InnoDB AUTO_INCREMENT=10 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

SET FOREIGN_KEY_CHECKS=1;
