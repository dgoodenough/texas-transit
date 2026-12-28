"""A DFW-style map page for each big metro (study/site_parity.md, phase 2).

    python tools/build_metro_pages.py [ids]     -> docs/metros/<id>.html (+ docs/metros/<id>_layers/)
    TEXAS_GROWTH=best python tools/build_metro_pages.py [ids]   -> the best case's, docs/metros/<id>-best.html (texas/case.py)

Each page is DFW Transit's map (vendor/dfw-transit dfwt/webmap.py, through metro/pages.py) on the metro's
generated network (urban/generated/<id>/, named by metro/names.py) and its own model: line and station
pages, the door-to-door trip planner, the data layers and the diagram. Its scenarios are the plan's three
schedules (study/timing.py, docs/data/timeline.json): every line opens in the year that schedule opens it.
"""
import csv
import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VENDOR = os.environ.get("DFW_TRANSIT") or os.path.join(ROOT, "vendor", "dfw-transit")   # another checkout, to test
sys.path.insert(0, os.path.join(ROOT, "study"))
sys.path.insert(1, ROOT)
from texas import case  # noqa: E402
os.environ.setdefault("METRO_HOME", os.path.join(ROOT, "urban"))
os.environ.setdefault("OMP_NUM_THREADS", "2")

BIG = ["houston", "san-antonio", "austin", "el-paso", "rio-grande-valley"]
LABELS = {"ratio": "Best ratio first", "metros_first": "Metros first", "whole_map": "The whole map"}
OUT = os.path.join(ROOT, "docs", "metros")


def schedules(metro_id):
    """{scenario: {line_id: opening year}} from the plan's timeline."""
    T = json.load(open(case.named(os.path.join(ROOT, "docs", "data", "timeline.json")), encoding="utf-8"))
    rows = list(csv.DictReader(open(os.path.join(ROOT, "urban", "generated", metro_id, "lines.csv"), encoding="utf-8")))
    by_cand = {}
    for r in rows:
        mm = re.search(r"generated \(([A-Z]+\d+)\)", r.get("notes", ""))
        if mm:
            by_cand[mm.group(1)] = r["line_id"]
    out = {}
    for key in LABELS:
        when = T["scenarios"][key]["when"]
        out[key] = {by_cand[pid.split(":", 1)[1]]: w[1] for pid, w in when.items()
                    if pid.startswith(metro_id + ":") and pid.split(":", 1)[1] in by_cand and w}
    return out


def drop_dfw_goal(path):
    """The trips chart's dotted 2M line is Dallas-Fort Worth's target: take it off the other metros' pages."""
    with open(path, encoding="utf-8") as f:
        h = f.read()
    i = h.index('let svg = `<line class="goal"')
    h = h[:i] + "let svg = '';" + h[h.index("\n", i):]
    assert h.count(".concat([2e6])") == 1
    with open(path, "w", encoding="utf-8") as f:
        f.write(h.replace(".concat([2e6])", ""))


def people(metro_id, best):
    """The metro's people in 2100, as its model runs have them."""
    with open(case.named(os.path.join(ROOT, "urban", "generated", metro_id, "summary.json"), best), encoding="utf-8") as f:
        return json.load(f)["future"]["2100"]["pop"]


def add_switch(path, metro_id, best):
    """The Growth switch, under the plan menu: two links between the metro's two pages that keep the year, plan and trip."""
    m = [f"{people(metro_id, b) / 1e6:.1f}" for b in (False, True)]
    note = (f"Best case: every county keeps growing on its own trend, to {m[1]} million people here in 2100 instead of {m[0]} million. "
            "Same lines and rules; opening years differ." if best else
            f"Growth adds up to the Census projection: {m[0]} million people here in 2100. Best case: {m[1]} million.")
    links = "".join(f'<a href="{metro_id}{end}.html"{cur}>{label}</a>' for end, label, cur in
                    (("", "Expected growth", "" if best else ' aria-current="true"'),
                     ("-best", "Best case", ' aria-current="true"' if best else "")))
    css = ("#growth{display:inline-flex;border:1px solid var(--rule);border-radius:6px;overflow:hidden;align-self:flex-start}"
           "#growth a{padding:6px 12px;font-size:.84rem;font-weight:600;color:var(--sub);text-decoration:none}"
           "#growth a[aria-current]{background:var(--ink);color:var(--panel,var(--bg))}")
    block = (f'<div class="stack" data-growth>\n    <span class="l" hidden>Growth</span>\n    <nav id="growth" aria-label="Growth">{links}</nav>\n'
             f'    <div class="hint">{note}</div>\n  </div>\n  '
             "<script>document.getElementById('growth').addEventListener('click', e => { const a = e.target.closest('a'); "
             "if (a) a.href = a.href.split('#')[0] + location.hash; });</script>\n  ")
    with open(path, encoding="utf-8") as f:
        h = f.read()
    at = '<div class="row">\n    <span id="year">'
    assert h.count(at) == 1 and h.count("</style>") >= 1 and "data-growth" not in h
    h = h.replace("</style>", css + "\n</style>", 1).replace(at, block + at)
    with open(path, "w", encoding="utf-8") as f:
        f.write(h)


def main(ids):
    import urban_metros
    sys.path = [p for p in sys.path if "dfw-transit" not in p]
    sys.path.insert(0, VENDOR)
    for k in [k for k in sys.modules if k.split(".")[0] in ("metro", "dfwt")]:
        del sys.modules[k]
    from metro import generate, pages
    if case.BEST:   # the page's model on the best case's growth, as study/metro_values.py --best
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import build_metro_registry
        trend, entry = build_metro_registry.county_trend("county_growth_best.csv"), generate.registry_entry

        def on_trend(mid, m):
            e = entry(mid, m)
            return {**e, "growth": build_metro_registry.growth(e["county_fips"], trend, mid)}
        generate.registry_entry = on_trend
    reg = {m["id"]: m for m in json.load(open(os.path.join(ROOT, "urban", "metros.json"), encoding="utf-8"))["metros"]}
    os.makedirs(OUT, exist_ok=True)
    for mid in ids:
        t0 = time.time()
        out = os.path.join(OUT, f"{mid}{'-best' if case.BEST else ''}.html")
        m = reg[mid]
        name = m["name"].split(",")[0].split("-")[0]
        if mid == "rio-grande-valley":
            name = "Rio Grande Valley"
        sub = (f"The statewide plan's network for {name}: switch between its three schedules, drag the year, plan a trip "
               "from any address. Generated by DFW Transit's generator; speculative, not an official plan.")
        pages.build(mid, schedules(mid), LABELS, out,
                    policies=urban_metros.policies(m), budget_musd_per_year=m["budget_musd"] / 30,
                    title=f"{name} Transit", sub=sub, back_href="../map.html" + ("?growth=best" if case.BEST else ""), back_text="The statewide map", start_year=2050)
        drop_dfw_goal(out)
        add_switch(out, mid, case.BEST)
        print(f"{mid}: {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main(sys.argv[1:] or BIG)
