CREATE TABLE openings (
    opening TEXT PRIMARY KEY,
    facility TEXT NOT NULL REFERENCES facilities(facility),
    begin INTEGER NOT NULL,
    end INTEGER NOT NULL CHECK(end>begin),
    source TEXT NOT NULL,
    revision INTEGER NOT NULL DEFAULT 1,
    state TEXT NOT NULL DEFAULT 'announced' CHECK(state IN ('announced','cancelled')),
    UNIQUE(facility,begin,end)
);
CREATE TABLE closures (
    closure TEXT PRIMARY KEY,
    facility TEXT NOT NULL REFERENCES facilities(facility),
    begin INTEGER NOT NULL,
    end INTEGER NOT NULL CHECK(end>begin),
    reason TEXT NOT NULL
);
