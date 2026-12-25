"""The one-page coach report. Needs `docker compose up -d` and a loaded database."""

import unittest

import matplotlib.pyplot as plt

import report


class ReportTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = report.fetch_workload()
        cls.minutes = report.left_back_minutes()
        cls.cover = report.cover_appearances()
        cls.europe = report.fetch_after_europe()
        cls.figure = report.report_page(cls.rows, *cls.minutes,
                                        cls.cover, cls.europe)
        cls.figure.canvas.draw()

    @classmethod
    def tearDownClass(cls):
        plt.close(cls.figure)

    def texts(self):
        return [text for text in self.figure.findobj(plt.Text)
                if text.get_visible() and text.get_text().strip()]

    def test_numbers_in_the_findings(self):
        totals, _, available = self.minutes
        first, second, *_ = report.findings(self.rows, totals, available, self.cover,
                                            self.europe)
        self.assertIn("played 93% of", first)
        self.assertIn("Three deputies covered the other 208 at left-back", first)
        self.assertIn("34 matches and 2,912 minutes. After 8 of those", second)

    def test_finding_3_stops_if_a_deputy_covered_twice(self):
        totals, _, available = self.minutes
        with self.assertRaises(SystemExit):
            report.findings(self.rows, totals, available,
                            self.cover | {"Gumny": 2}, self.europe)

    def test_finding_4_points_after_europe(self):
        self.assertEqual(self.europe[True][:2], (10, 23))
        self.assertEqual(self.europe[False][:2], (8, 17))
        totals, _, available = self.minutes
        fourth = report.findings(self.rows, totals, available, self.cover, self.europe)[3]
        self.assertIn("2.30 points per match", fourth)
        self.assertIn("(10 matches) and 2.13 in the other 8.", fourth)

    def test_footnote_links_to_the_source(self):
        links = [t.get_url() for t in self.texts() if t.get_text() == report.FOOTNOTE]
        self.assertEqual(links, [report.FOOTNOTE_URL])

    def test_text_stays_inside_the_side_margins(self):
        renderer = self.figure.canvas.get_renderer()
        right = self.figure.bbox.x1 - report.MARGIN
        outside = [t.get_text() for t in self.texts()
                   for box in [t.get_window_extent(renderer)]
                   if box.x0 < report.MARGIN - 0.5 or box.x1 > right + 0.5]
        self.assertEqual(outside, [])

    def test_page_is_a4(self):
        width, height = self.figure.get_size_inches() * 25.4
        self.assertEqual((round(width), round(height)), (210, 297))

    def test_no_text_below_10_points(self):
        self.assertGreaterEqual(min(t.get_fontsize() for t in self.texts()), 10)

    def test_all_text_is_on_the_page(self):
        renderer = self.figure.canvas.get_renderer()
        page = self.figure.bbox
        outside = [t.get_text() for t in self.texts()
                   for box in [t.get_window_extent(renderer)]
                   if box.x0 < 0 or box.y0 < 0 or box.x1 > page.x1 or box.y1 > page.y1]
        self.assertEqual(outside, [])


if __name__ == "__main__":
    unittest.main()
