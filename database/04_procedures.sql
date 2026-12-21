SET NAMES utf8mb4;

CREATE PROCEDURE `p_query_application_by_status`(
    IN p_status VARCHAR(20)
)
SELECT *
FROM v_application_details
WHERE `申请状态` = p_status ;

CREATE PROCEDURE `p_query_driver_by_department`(
    IN p_department_id INT
)
SELECT *
FROM v_driver_info
WHERE `部门编号` = p_department_id ;

CREATE PROCEDURE `p_query_vehicle_by_status`(
    IN p_status VARCHAR(20)
)
SELECT *
FROM v_vehicle_info
WHERE `车辆状态` = p_status ;

CREATE PROCEDURE `p_query_vehicle_statistics`()
SELECT *
FROM v_vehicle_statistics ;
