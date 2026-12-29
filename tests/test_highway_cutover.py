"""The highway study (study/highway_cutover.py) values lines as the plan does and quotes the current plan."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "study"))
import highway_cutover as hc  # noqa: E402


@unittest.skipIf(os.environ.get("TEXAS_GROWTH") == "best", "the study is written on expected growth")
class HighwayCutoverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.R = hc.run()

    def test_lines_are_valued_as_the_plan_values_them(self):
        for p in self.R["P"]:
            self.assertAlmostEqual(hc.line_bcr(p), p["bcr"], delta=0.002, msg=p["id"])

    def test_the_report_is_the_current_plans(self):
        with open(hc.OUT, encoding="utf-8") as f:
            self.assertEqual(f.read(), hc.report(self.R))   # else: python study/highway_cutover.py

    def test_new_traffic_only_lowers_what_a_lane_returns(self):
        got = [hc.highway(60, elasticity=e)["bcr"] for e in (0.0, 0.3, 0.6, 1.0)]
        self.assertEqual(got, sorted(got, reverse=True))
        self.assertAlmostEqual(hc.highway(60, elasticity=1.0, ramp=1, ext=0.0)["bcr"], 0.0)   # full at once: no relief

    def test_the_tipping_point_ties_the_two(self):
        H = hc.per_metro_cutover(self.R["P"], cost_per_lane_mile=self.R["base_cost"], elasticity=self.R["tie"])
        self.assertAlmostEqual(hc.st.median(H.values()), self.R["together"], places=3)

    def test_what_the_short_answer_says_outright(self):
        res, n = self.R["res"], len(self.R["P"])
        self.assertEqual([len(res[k]["above"]) for k in ("partial", "law", "law_worst")], [n] * 3)
        self.assertGreater(res["base"]["h"], self.R["together"])
        self.assertLess(len(res["base"]["above"]), n / 2)   # docs/index.html and docs/plan.html say so too

    def test_the_story_and_the_plan_link_to_it(self):
        for page in ("index", "plan"):
            with open(os.path.join(ROOT, "docs", f"{page}.html"), encoding="utf-8") as f:
                self.assertEqual(f.read().count("blob/main/study/highway_cutover.md"), 1, page)


if __name__ == "__main__":
    unittest.main()
