"""The best case (texas/case.py) differs from the standard one in growth and nothing else."""
import csv
import glob
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "study"))


def rows(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def data(name):
    with open(os.path.join(ROOT, "docs", "data", name), encoding="utf-8") as f:
        return json.load(f)


class BestCaseTests(unittest.TestCase):
    def test_metro_lines_costs_and_order_are_the_same(self):
        found = glob.glob(os.path.join(ROOT, "urban", "generated", "*", "values.csv"))
        self.assertGreater(len(found), 5)
        for path in found:
            for k in ("cand_id", "order", "capital_added_musd", "opex_musd_yr"):
                self.assertEqual([r[k] for r in rows(path)], [r[k] for r in rows(path.replace("values.csv", "values_best.csv"))], path)

    def test_the_two_runs_have_the_same_projects(self):
        a, b = data("timeline.json"), data("timeline_best.json")
        self.assertEqual((a["growth"], b["growth"]), ("census", "best"))
        self.assertEqual({p["id"] for p in a["projects"]}, {p["id"] for p in b["projects"]})
        hsr = [{p["id"]: p["capital"] for p in T["projects"] if p["layer"] != "urban"} for T in (a, b)]
        self.assertEqual(*hsr)
        self.assertEqual(a["dfw"]["spent"], b["dfw"]["spent"])
        self.assertEqual(a["texas_pop"], b["texas_pop_other"])
        self.assertGreater(b["texas_pop"]["2100"], a["texas_pop"]["2100"])

    def test_the_standard_case_is_the_default(self):
        from texas import case
        if "TEXAS_GROWTH" not in os.environ:
            self.assertTrue(case.COUNTY_GROWTH.endswith("county_growth.csv"))

    def test_the_report_quotes_the_runs(self):
        import best_case
        with open(best_case.OUT, encoding="utf-8") as f:
            self.assertIn(best_case.table(), f.read())   # else: python study/best_case.py

    def test_every_statewide_page_has_the_switch(self):
        for page in ("index", "plan", "map"):
            with open(os.path.join(ROOT, "docs", f"{page}.html"), encoding="utf-8") as f:
                h = f.read()
            self.assertEqual((h.count('src="growth.js"'), h.count("data-growth="), h.count("growthSwitch(T);")), (1, 1, 1), page)


if __name__ == "__main__":
    unittest.main()
