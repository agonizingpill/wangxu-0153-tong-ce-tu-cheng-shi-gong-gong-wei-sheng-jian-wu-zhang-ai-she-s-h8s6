-- 借椅单配车：发车决定按借椅单号固定车型、门宽与到访时刻。
CREATE TABLE IF NOT EXISTS vehicle_dispatches (
    request TEXT PRIMARY KEY,
    minute INTEGER NOT NULL,
    narrow_door INTEGER NOT NULL CHECK(narrow_door>=50),
    wide_door INTEGER NOT NULL CHECK(wide_door>=50),
    vehicle TEXT NOT NULL CHECK(vehicle IN ('narrow','wide')),
    door INTEGER NOT NULL CHECK(door>=50),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 名录里退管旧址可以远多于在册公厕；门宽查询与随车名单都先按状态收窄，
-- 让三万条退管记录不进入扫描。
CREATE INDEX IF NOT EXISTS idx_facilities_state_door ON facilities(state,door);
CREATE INDEX IF NOT EXISTS idx_vehicle_dispatches_vehicle ON vehicle_dispatches(vehicle,door);
