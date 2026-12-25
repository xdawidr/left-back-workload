"""Left-back minutes. Needs `docker compose up -d` and a loaded database."""

import unittest

from report import left_back_minutes


class LeftBackTest(unittest.TestCase):
    def test_every_lech_minute_is_covered_once(self):
        totals, matches, available = left_back_minutes()
        self.assertEqual(totals, {"Gurgul": 2702, "Moutinho": 45,
                                  "Bartczak": 73, "Gumny": 90})
        self.assertEqual((matches, available), (32, 2910))
        self.assertEqual(sum(totals.values()), available)


if __name__ == "__main__":
    unittest.main()
