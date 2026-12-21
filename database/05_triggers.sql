SET NAMES utf8mb4;

CREATE TRIGGER `trg_vehicleuse_after_insert` AFTER INSERT ON `vehicleuse` FOR EACH ROW UPDATE vehicle
SET Status = '使用中'
WHERE VehicleID = NEW.VehicleID
AND NEW.ActualEnd IS NULL
AND Status IN ('空闲', '使用中');

CREATE TRIGGER `trg_vehicleuse_after_update` AFTER UPDATE ON `vehicleuse` FOR EACH ROW UPDATE vehicle
SET
    -- 更新车辆状态
    Status = CASE
        WHEN Status IN ('维修中', '停用')
            THEN Status
        WHEN NEW.ActualEnd IS NULL
            THEN '使用中'
        ELSE '空闲'
    END,
    -- 更新车辆当前里程
    CurrentMileage = CASE
        WHEN NEW.ActualEnd IS NOT NULL
             AND NEW.EndMileage IS NOT NULL
        THEN GREATEST(
            COALESCE(CurrentMileage, 0),
            NEW.EndMileage
        )
        ELSE CurrentMileage
    END
WHERE VehicleID = NEW.VehicleID;
