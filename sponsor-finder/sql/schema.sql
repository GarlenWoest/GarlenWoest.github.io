-- One row per cleaned filing, plus a lookup table for employers.
DROP TABLE IF EXISTS filings;
DROP TABLE IF EXISTS employers;

CREATE TABLE employers (
    employer_id   INTEGER PRIMARY KEY,
    clean_name    TEXT NOT NULL UNIQUE,
    display_name  TEXT NOT NULL,
    maybe_exempt  INTEGER NOT NULL          -- 1 if the name looks like a university or hospital (a guess)
);

CREATE TABLE filings (
    filing_id    INTEGER PRIMARY KEY,
    employer_id  INTEGER NOT NULL REFERENCES employers(employer_id),
    family       TEXT NOT NULL,             -- Data and Analytics, Finance, Consulting
    title        TEXT NOT NULL,
    city         TEXT,
    state        TEXT NOT NULL,
    wage         REAL NOT NULL,             -- yearly pay in US dollars
    wage_level   TEXT,                      -- I to IV, NULL if the filing has none
    is_new_hire  INTEGER NOT NULL           -- 1 if the filing covers at least one new hire
);

CREATE INDEX idx_filings_search ON filings (family, state, wage);
CREATE INDEX idx_filings_employer ON filings (employer_id);
