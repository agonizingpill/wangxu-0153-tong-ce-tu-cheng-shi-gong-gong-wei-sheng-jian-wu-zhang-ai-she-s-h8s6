CREATE TABLE access_requests (
    request TEXT PRIMARY KEY,
    x INTEGER NOT NULL,
    y INTEGER NOT NULL,
    minute INTEGER NOT NULL,
    radius INTEGER NOT NULL,
    min_door INTEGER NOT NULL,
    max_slope REAL NOT NULL,
    need TEXT NOT NULL,
    query TEXT NOT NULL,
    selected TEXT REFERENCES facilities(facility),
    block_version INTEGER,
    facility_revision INTEGER,
    inspection TEXT REFERENCES inspections(inspection),
    inspection_revision INTEGER,
    opening TEXT REFERENCES openings(opening),
    opening_revision INTEGER,
    state TEXT NOT NULL DEFAULT 'recommended' CHECK(state IN ('recommended','review'))
);
