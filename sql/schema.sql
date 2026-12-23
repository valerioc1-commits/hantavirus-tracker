PRAGMA foreign_keys = ON;
CREATE TABLE us_surveillance (
    state_fips TEXT NOT NULL,
    state_name TEXT NOT NULL,
    onset_period TEXT NOT NULL,
    outcome TEXT NOT NULL CHECK (outcome IN ('Alive','Dead','Unknown')),
    cases INTEGER NOT NULL CHECK (cases >= 0),
    PRIMARY KEY (state_fips,onset_period,outcome)
);
CREATE TABLE outbreak_reports (
    event_id TEXT NOT NULL,
    report_id TEXT PRIMARY KEY,
    published_date TEXT NOT NULL,
    as_of_date TEXT NOT NULL,
    confirmed INTEGER NOT NULL CHECK (confirmed >= 0),
    probable INTEGER NOT NULL CHECK (probable >= 0),
    suspected INTEGER NOT NULL CHECK (suspected >= 0),
    inconclusive INTEGER NOT NULL CHECK (inconclusive >= 0),
    reported_deaths INTEGER NOT NULL CHECK (reported_deaths >= 0),
    confirmed_deaths INTEGER,
    probable_deaths INTEGER,
    status TEXT NOT NULL,
    revision_note TEXT NOT NULL,
    source_url TEXT NOT NULL UNIQUE,
    CHECK (as_of_date <= published_date),
    CHECK (reported_deaths <= confirmed+probable+suspected+inconclusive)
);
CREATE VIEW us_by_year AS
SELECT onset_period, SUM(cases) AS cases,
       SUM(CASE WHEN outcome='Dead' THEN cases ELSE 0 END) AS deaths,
       SUM(CASE WHEN outcome='Alive' THEN cases ELSE 0 END) AS alive,
       SUM(CASE WHEN outcome='Unknown' THEN cases ELSE 0 END) AS unknown_outcome
FROM us_surveillance GROUP BY onset_period;
CREATE VIEW us_by_state AS
SELECT state_fips,state_name,SUM(cases) AS cases,
       SUM(CASE WHEN outcome='Dead' THEN cases ELSE 0 END) AS deaths,
       SUM(CASE WHEN outcome='Unknown' THEN cases ELSE 0 END) AS unknown_outcome
FROM us_surveillance GROUP BY state_fips,state_name;
CREATE VIEW outbreak_timeline AS
SELECT *, confirmed+probable+suspected+inconclusive AS total_reported,
       ROUND(100.0*reported_deaths/NULLIF(confirmed+probable+suspected+inconclusive,0),1) AS reported_death_ratio_pct
FROM outbreak_reports;
CREATE VIEW outbreak_latest AS
SELECT t.* FROM outbreak_timeline t
WHERE NOT EXISTS (
    SELECT 1 FROM outbreak_reports n
    WHERE n.event_id=t.event_id AND n.published_date>t.published_date
);
