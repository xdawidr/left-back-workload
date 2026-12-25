-- Matches of 2026/27: Lech Poznan's competitive matches, and Poland U21 matches
-- (qualifiers and friendlies), loaded from data/public/matches.csv.

CREATE TABLE IF NOT EXISTS matches (
    match_id    text    PRIMARY KEY,               -- own id, e.g. lech-2026-07-16
    match_date  date    NOT NULL,                  -- local date of the match
    competition text    NOT NULL,
    home_team   text    NOT NULL,
    away_team   text    NOT NULL,
    home_goals  integer NOT NULL,                  -- after extra time, without penalties
    away_goals  integer NOT NULL,
    extra_time  boolean NOT NULL
);

CREATE TABLE IF NOT EXISTS players (
    player_id text PRIMARY KEY,                    -- own id
    name      text NOT NULL
);

-- NULL means "unknown", never "no" or zero.
CREATE TABLE IF NOT EXISTS player_match_stats (
    match_id  text    NOT NULL REFERENCES matches,
    player_id text    NOT NULL REFERENCES players,
    team      text    NOT NULL,                    -- the player's team in this match
    appeared  boolean,
    minutes   integer CHECK (minutes BETWEEN 0 AND 120),  -- no stoppage time
    source    text    NOT NULL,                    -- where this row was collected from
    PRIMARY KEY (match_id, player_id),
    CHECK (minutes IS NULL OR appeared IS TRUE)
);
