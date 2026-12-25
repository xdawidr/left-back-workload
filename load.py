"""Load data/public/matches.csv into PostgreSQL.

Safe to run again: unchanged rows are not rewritten.
"""

import csv
import os
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parent
SCHEMA = ROOT / "sql" / "schema.sql"
MATCHES = ROOT / "data" / "public" / "matches.csv"

PLAYER_ID = "gurgul"
PLAYER_NAME = "Michał Gurgul"
TEAM_IDS = {"Lech": "lech", "Poland U21": "u21"}  # used in match ids


def connect():
    """Connect to the database from docker-compose.yml. Never print the password."""
    password = os.environ.get("POSTGRES_PASSWORD")
    if not password:
        for line in (ROOT / ".env").read_text().splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "POSTGRES_PASSWORD":
                password = value.strip().strip("\"'")
    return psycopg.connect(host="127.0.0.1", port=5432, dbname="workload",
                           user="workload", password=password)


BOOLEANS = {"true": True, "false": False, "": None}


def read_matches():
    """Return one {"match": ..., "stats": ...} per CSV row. An empty cell means unknown."""
    with MATCHES.open(newline="", encoding="utf-8") as file:
        rows = []
        for row in csv.DictReader(file):
            match_id = f"{TEAM_IDS[row['team']]}-{row['match_date']}"
            rows.append({
                "match": {
                    "match_id": match_id,
                    **{key: row[key] for key in
                       ("match_date", "competition", "home_team", "away_team")},
                    "home_goals": int(row["home_goals"]),
                    "away_goals": int(row["away_goals"]),
                    "extra_time": BOOLEANS[row["extra_time"]],
                },
                "stats": {
                    "match_id": match_id,
                    "player_id": PLAYER_ID,
                    "team": row["team"],
                    "appeared": BOOLEANS[row["appeared"]],
                    "minutes": int(row["minutes"]) if row["minutes"] else None,
                    "source": row["source"],
                },
            })
    return rows


def upsert(cursor, table, key, rows):
    """Insert rows; update an existing row only if a value differs."""
    columns = list(rows[0])
    others = [c for c in columns if c not in key]
    cursor.executemany(
        f"INSERT INTO {table} AS t ({', '.join(columns)}) "
        f"VALUES ({', '.join(f'%({c})s' for c in columns)}) "
        f"ON CONFLICT ({', '.join(key)}) DO UPDATE "
        f"SET {', '.join(f'{c} = EXCLUDED.{c}' for c in others)} "
        f"WHERE {' OR '.join(f't.{c} IS DISTINCT FROM EXCLUDED.{c}' for c in others)}",
        rows,
    )


def main():
    rows = read_matches()
    # One transaction: either everything is loaded or nothing is.
    with connect() as connection, connection.cursor() as cursor:
        cursor.execute(SCHEMA.read_text())
        upsert(cursor, "matches", ["match_id"], [row["match"] for row in rows])
        upsert(cursor, "players", ["player_id"],
               [{"player_id": PLAYER_ID, "name": PLAYER_NAME}])
        upsert(cursor, "player_match_stats", ["match_id", "player_id"],
               [row["stats"] for row in rows])
    print(f"loaded {len(rows)} matches for {PLAYER_NAME}")


if __name__ == "__main__":
    main()
