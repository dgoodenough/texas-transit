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
        trips = [T["scenarios"]["ratio"]["yearly"][-1]["dfw_trips_day"] for T in (a, b)]
        self.assertGreater(trips[1], trips[0])   # DFW Transit's own best case (data/dfw/dfw_plan_best.json)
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


class MetroPageTests(unittest.TestCase):
    def test_each_metro_map_has_a_best_case_twin(self):
        folder = os.path.join(ROOT, "docs", "metros")
        std = [f for f in os.listdir(folder) if f.endswith(".html") and not f.endswith("-best.html")]
        self.assertEqual(len(std), 5)
        for f in std:
            mid = f[:-5]
            for name, here in ((f, f), (f"{mid}-best.html", f"{mid}-best.html")):
                with open(os.path.join(folder, name), encoding="utf-8") as fh:
                    h = fh.read()
                self.assertEqual(h.count("data-growth"), 1, name)
                self.assertIn(f'<a href="{here}" aria-current="true">', h)
                self.assertIn(f'href="{mid}.html"', h)
                self.assertIn(f'href="{mid}-best.html"', h)
                self.assertEqual(h.count("../map.html?growth=best"), int("-best" in name), name)

    def test_the_best_case_trip_planner_hands_over_to_the_best_case_maps(self):
        for name, best in (("intercity.json", False), ("intercity_best.json", True)):
            pages = [v["page"] for v in data(name)["local"].values() if v["page"].startswith("metros/")]
            self.assertTrue(pages)
            self.assertEqual({p.endswith("-best.html") for p in pages}, {best})


if __name__ == "__main__":
    unittest.main()
