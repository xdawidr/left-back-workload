"""Checks against the loaded database. Needs `docker compose up -d`.

Rows are summed in Python so that the analysis SQL stays in sql/.
"""

import subprocess
import sys
import unittest
from datetime import date

from load import PLAYER_ID, ROOT, connect

CUTOFF = date(2026, 12, 17)


def run_load():
    subprocess.run([sys.executable, str(ROOT / "load.py")], check=True,
                   capture_output=True)


def fetch(query, params=()):
    with connect() as connection:
        return connection.execute(query, params).fetchall()


class LoadTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        run_load()
        cls.rows = fetch(
            "SELECT match_date, appeared, minutes, source, "
            "home_team, away_team, home_goals, away_goals, team "
            "FROM matches JOIN player_match_stats USING (match_id) "
            "WHERE player_id = %s ORDER BY match_date", (PLAYER_ID,))
        cls.lech = [r for r in cls.rows if r[8] == "Lech"]
        cls.u21 = [r for r in cls.rows if r[8] == "Poland U21"]

    def totals(self, rows):
        """Return (appearances, minutes)."""
        return (sum(r[1] is True for r in rows),
                sum(r[2] for r in rows if r[2] is not None))

    def on(self, month, day):
        [row] = [r for r in self.rows if r[0] == date(2026, month, day)]
        return row

    def test_36_matches(self):
        self.assertEqual(fetch("SELECT count(*) FROM matches"), [(36,)])
        self.assertEqual((len(self.lech), len(self.u21)), (32, 4))

    def test_before_17_december(self):
        before = [r for r in self.lech if r[0] < CUTOFF]
        self.assertEqual(self.totals(before), (30, 2612))

    def test_lech_total(self):
        self.assertEqual(self.totals(self.lech), (31, 2702))

    def test_total_with_u21(self):
        self.assertEqual(self.totals(self.rows), (34, 2912))

    def test_u21_matches(self):
        # (appeared, minutes)
        expected = {(9, 30): (True, 90), (10, 5): (True, 90),
                    (11, 13): (False, None), (11, 17): (True, 30)}
        for (month, day), values in expected.items():
            self.assertEqual(self.on(month, day)[1:3], values)

    def test_did_not_play_against_cracovia(self):
        row = self.on(12, 13)
        self.assertEqual(row[4], "Cracovia")
        self.assertEqual(row[1:3], (False, None))

    def test_every_row_has_a_source(self):
        self.assertEqual([r for r in self.rows if not r[3].strip()], [])

    def test_score_excludes_penalties(self):
        self.assertEqual(self.on(7, 29)[6:8], (1, 4))

    def test_second_load_changes_nothing(self):
        # xmin changes whenever a row is rewritten, even with the same values.
        def snapshot():
            return [fetch(f"SELECT xmin::text, t::text FROM {table} AS t ORDER BY 2")
                    for table in ("matches", "players", "player_match_stats")]

        before = snapshot()
        run_load()
        self.assertEqual(snapshot(), before)


if __name__ == "__main__":
    unittest.main()
