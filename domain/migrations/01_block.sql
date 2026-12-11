CREATE TABLE IF NOT EXISTS demo_manifest (
    fixture TEXT PRIMARY KEY,
    installed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE walk_blocks (
    block TEXT PRIMARY KEY,
    district TEXT NOT NULL,
    x INTEGER NOT NULL,
    y INTEGER NOT NULL,
    accessible_paths INTEGER NOT NULL CHECK(accessible_paths>0),
    version INTEGER NOT NULL DEFAULT 1,
    state TEXT NOT NULL DEFAULT 'reachable' CHECK(state IN ('reachable','blocked')),
    UNIQUE(district,x,y)
);
