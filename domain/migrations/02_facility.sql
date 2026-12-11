CREATE TABLE facilities (
    facility TEXT PRIMARY KEY,
    block TEXT NOT NULL REFERENCES walk_blocks(block),
    alias TEXT NOT NULL,
    door INTEGER NOT NULL CHECK(door>=50),
    slope REAL NOT NULL CHECK(slope>=0),
    room TEXT NOT NULL CHECK(room IN ('all_gender','women','men')),
    revision INTEGER NOT NULL DEFAULT 1,
    state TEXT NOT NULL DEFAULT 'managed' CHECK(state IN ('managed','retired')),
    UNIQUE(block,alias)
);
