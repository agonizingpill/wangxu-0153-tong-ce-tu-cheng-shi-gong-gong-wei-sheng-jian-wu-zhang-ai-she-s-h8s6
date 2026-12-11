CREATE TABLE inspections (
    inspection TEXT PRIMARY KEY,
    facility TEXT NOT NULL REFERENCES facilities(facility),
    minute INTEGER NOT NULL,
    features TEXT NOT NULL,
    door_measured INTEGER NOT NULL,
    result TEXT NOT NULL CHECK(result IN ('passed','failed')),
    revision INTEGER NOT NULL DEFAULT 1,
    state TEXT NOT NULL DEFAULT 'published' CHECK(state IN ('published','void')),
    UNIQUE(facility,minute)
);
