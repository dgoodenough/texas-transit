"""The December 2026 review's fixes stay fixed (study/review.md)."""
import csv
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "study"))
from texas import hsr, intercity as ic  # noqa: E402
import timing  # noqa: E402


def rows(*path):
    with open(os.path.join(ROOT, *path), encoding="utf-8") as f:
        return list(csv.DictReader(f))


class DemandTests(unittest.TestCase):
    def test_growth_adds_up_to_the_census_projection(self):
        r = rows("data", "zones", "county_growth.csv")
        us = {y: sum(float(x[f"pop_{y}"]) for x in r) / 1e6 for y in (2020, 2050, 2100)}
        self.assertAlmostEqual(us[2050] / us[2020], 360.64 / 331.45, places=3)
        self.assertAlmostEqual(us[2100] / us[2020], 365.56 / 331.45, places=3)
        tx = sum(float(x["pop_2060"]) for x in r if x["county_fips"].startswith("48")) / 1e6
        self.assertAlmostEqual(tx, 42.6, delta=2.0)   # the Texas Demographic Center's middle projection

    def test_metros_use_the_same_growth(self):
        pop = {x["county_fips"]: x for x in rows("data", "zones", "county_growth.csv")}
        with open(os.path.join(ROOT, "urban", "metros.json"), encoding="utf-8") as f:
            h = next(m for m in json.load(f)["metros"] if m["id"] == "houston")
        want = sum(float(pop[c]["pop_2100"]) for c in h["county_fips"]) / sum(float(pop[c]["pop_2020"]) for c in h["county_fips"])
        self.assertAlmostEqual(h["growth"]["regional_pop"]["2100"], want, places=3)

    def test_neighbours_short_trips_are_not_intercity(self):
        p, zones = ic.load_params(), ic.load_zones()
        long_ = ic.base_trips(zones, p)
        all_ = ic.base_trips(zones, dict(p, long_trips_only=False))
        near, far = tuple(sorted(("12420_TX", "41700_TX"))), tuple(sorted(("19100_TX", "26420_TX")))
        self.assertLess(long_[near]["car"], 0.95 * all_[near]["car"])       # Austin - San Antonio
        self.assertGreater(long_[far]["car"], 0.95 * all_[far]["car"])      # Dallas - Houston


class CostTests(unittest.TestCase):
    def test_trains_are_added_where_riders_need_them(self):
        ids = ["TC"]
        base = hsr.pattern_opex_musd(ids)
        few = {("Brazos Valley", "Dallas"): 1000.0}
        many = {("Brazos Valley", "Dallas"): 100_000.0}
        self.assertEqual(hsr.pattern_opex_musd(ids, few), base)
        self.assertGreater(hsr.pattern_opex_musd(ids, many), base)

    def test_building_carries_interest(self):
        self.assertAlmostEqual(timing.interest(8), 1.128, places=2)
        self.assertGreater(timing.interest(8), timing.interest(2))

    def test_shared_track_is_paid_for_once(self):
        by = {}
        for p in timing.urban_projects():
            by.setdefault(p["metro"], []).append(p)
        for mid, ps in by.items():
            with open(os.path.join(ROOT, "urban", "generated", mid, "summary.json"), encoding="utf-8") as f:
                net = json.load(f)["capital_musd"]
            self.assertAlmostEqual(sum(p["capital_2025"] for p in ps), net, delta=1.0 + 0.001 * net, msg=mid)


class LineTests(unittest.TestCase):
    def test_a_line_opens_on_its_own_only_when_no_other_could_join_what_is_open(self):
        import metro_values
        for mid in {p["metro"] for p in timing.urban_projects()}:
            tables = {t: rows("urban", "generated", mid, t) for t in ("stations.csv", "line_stops.csv")}
            meet = metro_values.meets(tables)
            v = [r["line_id"] for r in sorted(rows("urban", "generated", mid, "values.csv"), key=lambda r: int(r["order"]))]
            for i, lid in enumerate(v):
                before = set(meet) - set(v[i:])
                if before and not meet[lid] & before:
                    self.assertFalse([l for l in v[i:] if meet[l] & before], f"{mid}: {lid} opens before it meets anything")

    def test_lines_taken_out_stay_out(self):
        with open(os.path.join(ROOT, "urban", "drop_lines.json"), encoding="utf-8") as f:
            book = {k: v for k, v in json.load(f).items() if not k.startswith("_")}
        ids = {p["id"] for p in timing.urban_projects()}
        self.assertFalse([c for m, d in book.items() for c in d if f"{m}:{c}" in ids])


class OrderTests(unittest.TestCase):
    def test_weak_projects_wait_for_the_strong_ones(self):
        # the Gulf Coast line, a fifth of its cost back, was second to open: neighbours paid for most of it
        with open(os.path.join(ROOT, "docs", "data", "timeline.json"), encoding="utf-8") as f:
            hsr = [p for p in json.load(f)["projects"] if p["layer"] == "hsr" and p.get("open")]
        strong = [p["open"] for p in hsr if p["bcr"] >= 0.5]
        weak = {p["id"]: p["open"] for p in hsr if p["bcr"] < 0.5}
        self.assertTrue(strong and weak)
        self.assertEqual({k: v for k, v in weak.items() if v < max(strong)}, {})


class ReadmeTests(unittest.TestCase):
    def test_readme_quotes_the_last_run(self):
        import plan_record
        with open(os.path.join(ROOT, "docs", "data", "timeline.json"), encoding="utf-8") as f:
            block = plan_record.readme_block(json.load(f))
        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as f:
            self.assertIn(block, f.read())   # else: python study/plan_record.py


if __name__ == "__main__":
    unittest.main()
