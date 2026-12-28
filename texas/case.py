"""Which growth the plan is valued on. The standard case scales the county trends to the Census projection; the best
case (TEXAS_GROWTH=best) lets every county keep its own trend. Only growth differs: the lines, their costs and every
other rule are the same (study/best_case.md)."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CASE = os.environ.get("TEXAS_GROWTH", "census")
if CASE not in ("census", "best"):
    raise SystemExit(f"TEXAS_GROWTH is {CASE!r}: census or best")
BEST = CASE == "best"


def named(path, best=None):
    """`path`, or its best-case twin (values.csv -> values_best.csv)."""
    stem, ext = os.path.splitext(path)
    return f"{stem}_best{ext}" if (BEST if best is None else best) else path


COUNTY_GROWTH = named(os.path.join(ROOT, "data", "zones", "county_growth.csv"))
