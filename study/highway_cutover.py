"""Highway cutover: when is a dollar on an urban transit line worth less than a dollar on widening a freeway?

    python study/highway_cutover.py          (after study/timing.py)

Writes study/highway_cutover.md. Directional only: one representative widened Texas urban freeway against the
plan's own urban lines (docs/data/timeline.json, expected growth), valued as study/timing.py values a line: 50 years
from opening at 3%, interest while it is built, travel growing with the metro, the same car externalities and
agglomeration share.

1. Capacity and capital. A freeway lane-mile's cost from recent Texas projects (HIGHWAY_PROJECTS) against the
   plan's lines' capital per route-km; a lane's throughput (LANE_VPH x occupancy) against a line's at the plan's
   headways and vehicle sizes (vendor/dfw-transit/config.json modes).
2. Use. What the money actually carries: passenger-km a day per $M, a lane at a typical Texas urban freeway's
   traffic against each line's model riders (2050).
3. Value. A widening is valued as travel time saved on a congested segment (BPR delay curve) at the plan's own
   value of time, plus the same 20% agglomeration share transit gets, minus crash and emission costs of any
   induced traffic (texas/benefits.json). Induced demand follows the fundamental law of road congestion
   (Duranton & Turner 2011): vehicle-km rise with lane-km at elasticity ELASTICITY, phased in over RAMP_YEARS,
   which takes back the time saved; induced drivers get the rule of half. Each line is set against a widening in its
   own metro that opens the same year. The widening's benefit-cost ratio is the cutover: a line whose ratio is below
   it delivers less per dollar.
"""
import functools
import json
import os
import statistics as st
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "study"))
import timing as tm  # noqa: E402

OUT = os.path.join(ROOT, "study", "highway_cutover.md")
CFG = json.load(open(os.path.join(ROOT, "vendor", "dfw-transit", "config.json"), encoding="utf-8"))
BEN = tm.BEN
PV = tm.PV_FACTOR                       # 25.7: 50 years at 3%
DAYS = tm.URBAN_DAYS                    # 300 weekday-equivalent days, as the transit side
MILE_KM = 1.609344

# ---------------------------------------------------------------- highway constants (2025 $)
# Recent Texas freeway widenings: (name, cost $M as reported, cost year, corridor miles, lanes added (both
# directions), what the cost covers). Lanes added are the new through lanes (general purpose or managed),
# not rebuilt ones or frontage roads; the cost is the whole project's, which is what a lane costs in practice
# (rebuilt interchanges, drainage, right of way).
HIGHWAY_PROJECTS = [
    ("I-35 Capital Express South, Austin (SH 71 - SH 45 SE)", 548, 2023, 9.0, 4,
     "2 non-tolled managed lanes each way, suburban (TxDOT Mobility35 FAQ)"),
    ("I-35 Capital Express North, Austin (US 290 E - SH 45 N)", 606, 2023, 11.5, 2,
     "1 managed lane each way (TxDOT Mobility35 FAQ)"),
    ("I-10 Katy Freeway, Houston (2003-2008)", 2800, 2005, 23.0, 7,
     "11 to 18 main + managed lanes; program cost incl. right of way (H-GAC 2008; FHWA project profile)"),
    ("I-635 LBJ Express, Dallas (2011-2015)", 2645, 2012, 13.0, 5,
     "2-3 managed lanes each way (taken as 2.5) over rebuilt main lanes (FHWA project profile)"),
    ("I-45 NHHIP, Houston (2024-2042)", 13000, 2024, 24.0, 4,
     "2 managed lanes each way plus rerouting downtown (Construction Dive / Equipment World 2024)"),
    ("I-35 Capital Express Central, Austin (US 290 E - SH 71)", 5600, 2024, 8.0, 4,
     "2 managed lanes each way, lowered freeway, decks removed (TxDOT; $4.5B on Texas Clear Lanes)"),
]
# FHWA National Highway Construction Cost Index (2003 Q1 = 1), approximate annual levels read from FHWA's
# series: flat near 1.5-1.6 from 2006 to 2016 after the 2004-06 jump, about 1.86 at the end of 2020 and
# about 3.16 in mid-2024 (70% above end-2020, Eno Center's NHCCI tables). 2025 taken as 2024.
NHCCI = {2005: 1.40, 2012: 1.55, 2023: 3.00, 2024: 3.16, 2025: 3.16}
HWY_COST_LOW, HWY_COST_HIGH = 20.0, 150.0   # $M per lane-mile: suburban add-a-lane; urban core rebuild

LANES_PER_DIRECTION = 4      # the widened freeway before the project: 4 + 4 lanes, adding 1 each way
AADT = 200_000               # vehicles a day on the main lanes (I-35 central Austin ~180,000, TTI;
                             # 244,000 on Austin-area main lanes in 2018, TxDOT): 25,000 a lane
LANE_VPH = 2000              # vehicles an hour a lane at capacity (HCM: 2,000-2,400 passenger cars, less
                             # with trucks and in queues)
OCC = BEN["urban_car_occupancy"]          # 1.1, the plan's commute occupancy
DELAY_MIN_PER_MILE = 0.35    # average delay per vehicle-mile over the day on the segment: e.g. 40% of
                             # traffic in peaks at about twice free-flow time (0.9 min/mile). With AADT and
                             # OCC it is about 470,000 person-hours a mile a year, a Texas Top 100 congested
                             # segment (the No. 1, West Loop 610, ~0.9-1.7M a mile; TTI/TxDOT 2021-2025)
DELAY_HIGH = 0.70            # sensitivity: a segment as congested as the very worst in Texas
BPR_POWER = 4                # delay grows with (volume / capacity)^4 (BPR curve)
VOT = CFG["ridership"]["b_ivt_per_min"] / CFG["ridership"]["b_per_dollar"] * 60   # $12/h: the plan's own
VOT_USDOT = 13.45 * 1.36     # USDOT 2016 local all-purpose $13.45/h (2014 $) x CPI-U 2014-2025: ~$18.3/h
AGGLOM = BEN["agglomeration_share"]["urban"]                                      # 20%, as transit
EXT_NONCONG = BEN["car_externality_per_vkm"]["urban"]["crashes"] + \
    BEN["car_externality_per_vkm"]["urban"]["emissions"]                          # $0.10 a vehicle-km
ELASTICITY = 1.0             # vehicle-km per lane-km, long run: Duranton & Turner 2011 (~1.0 for metro
                             # interstates); Handy & Boarnet 2014 for CARB: long run 0.6-1.0
ELASTICITY_PARTIAL = 0.6
BUILD_YEARS = 5              # a widening under construction: LBJ 2011-15, Katy 2003-08
RAMP_YEARS = 10              # induced traffic phases in over a decade (Duranton & Turner use 10-year changes;
                             # Katy Freeway peak times were back above pre-widening levels within ~6 years)

# ---------------------------------------------------------------- transit (the plan's own)
TRIP_KM = BEN["urban_car_km_per_new_trip"]   # 12 km: a new transit trip's length, as the car trip it replaces
MODES = ("brt", "metro", "commuter", "streetcar")
MODE_NAME = {"brt": "BRT", "metro": "Metro / light rail", "commuter": "Regional rail", "streetcar": "Streetcar"}
MAX_HEADWAY = {"metro": 2.5, "brt": 2.0, "commuter": 10.0, "streetcar": 6.0}   # practical minimums, for scale
USER = 1 / tm.URBAN_B_PER_DOLLAR                  # $8 a new trip to its rider
CARKM = tm.URBAN_WIDER_PER_TRIP                   # $2.32: car-km off the road x $0.25
AGG_T = USER * BEN["agglomeration_share"]["urban"]  # $1.60


def lane_mile_costs():
    rows = []
    for name, cost, year, miles, lanes, note in HIGHWAY_PROJECTS:
        lm = miles * lanes
        idx = NHCCI[2025] / NHCCI[year]
        rows.append({"name": name, "cost": cost, "year": year, "lane_miles": lm, "nominal": cost / lm,
                     "musd_2025": cost * idx / lm, "note": note})
    return rows


@functools.lru_cache(maxsize=None)
def traffic(metro, opens):
    """The freeway's traffic in each of the 50 years after `opens`, over today's (2025): it grows with the metro's
    people, as the lines' riders do (study/timing.py uplift); flat after 2100. None: it stays at today's."""
    if metro is None:
        return [1.0] * 50
    now = tm.metro_pop(metro, 2025)
    return [tm.metro_pop(metro, min(opens + t - 1, 2100)) / now for t in range(1, 51)]


def highway(cost_per_lane_mile, elasticity=0.0, delay=DELAY_MIN_PER_MILE, vot=VOT, ramp=RAMP_YEARS, ext=EXT_NONCONG,
            metro=None, opens=2030):
    """Benefit-cost ratio and its parts for one lane-mile added (one more lane each way on a mile of a
    4 + 4 lane freeway: 2 lane-miles), over the 50 years from opening at 3%, as study/timing.py values a line:
    traffic grows with the metro (`traffic`) and the money carries interest while it is built. Hours of delay grow
    in step with traffic: peaks spread, so not with the BPR curve's fourth power."""
    g = 1.0 / LANES_PER_DIRECTION                            # capacity +25%
    person_h = AADT * OCC * 365 * delay / 60                 # delay a corridor-mile a year, person-hours, today
    vkm_day = AADT * MILE_KM
    pv_time = pv_induced_users = pv_ext = 0.0
    for t, n in enumerate(traffic(metro, opens), start=1):
        i = elasticity * g * min(t / ramp, 1.0)              # induced vehicle-km, share of the traffic without it
        saved = 1 - ((1 + i) / (1 + g)) ** BPR_POWER         # share of delay per vehicle removed
        d = 1.03 ** -t
        pv_time += n * person_h * saved * vot * (1 + AGGLOM) * d
        pv_induced_users += n * 0.5 * i * person_h * saved * vot * d        # rule of half
        pv_ext += n * i * vkm_day * 365 * ext * d
    per_lane = 1e-6 / 2                                       # $ a corridor-mile -> $M a lane-mile
    b = (pv_time + pv_induced_users - pv_ext) * per_lane
    year1 = person_h * (1 - (1 / (1 + g)) ** BPR_POWER) * vot * (1 + AGGLOM) * per_lane
    cost = cost_per_lane_mile * tm.interest(BUILD_YEARS)
    return {"bcr": b / cost, "pv_benefit": b, "cost": cost, "year1": year1, "person_h": person_h}


# ---------------------------------------------------------------- transit lines
def lines():
    d = json.load(open(os.path.join(ROOT, "docs", "data", "timeline.json"), encoding="utf-8"))
    return [p for p in d["projects"] if p["layer"] == "urban"], d


def line_values(p, user=1.0, carkm=1.0, agg=1.0):
    """(benefits, costs) at opening, as study/timing.py ratio(), with the benefit parts scaled: travellers' gain,
    car-km avoided, agglomeration."""
    u = p["uplift"]
    ben = p["benefit"] * user + p["wider"] * carkm + p["agglom"] * agg * user
    margin = p["fares"] * u - p["opex"]
    return (ben * u + max(margin, 0.0)) * PV, p["capital"] * tm.interest(tm.BUILD_YEARS[p["mode"]]) + max(-margin, 0.0) * PV


def line_bcr(p, **scale):
    b, c = line_values(p, **scale)
    return b / c


def together(group):
    """The benefit-cost ratio of a group of lines as one."""
    v = [line_values(p) for p in group]
    return sum(b for b, _ in v) / sum(c for _, c in v)


def dfw_bcr():
    """Dallas-Fort Worth's plan as one stream, against today's network: 2025-2100, then 50 years at 2100's level."""
    rows, _, _ = tm.dfw_layer()
    b = c = 0.0
    for y in range(min(rows), 2151):
        r, d = rows[min(y, 2100)], 1.03 ** -(y - 2025)
        margin = r["fares"] - r["opex"]
        b += (r["benefit"] + r["wider"] + max(margin, 0.0)) * d
        c += ((r["spend"] if y <= 2100 else 0.0) + max(-margin, 0.0)) * d
    return b / c


def breakeven_trips_per_musd(h, value):
    """New daily trips (the average over 50 years) per $M of whole-life cost (capital + PV of operating cost) at which a
    line's ratio is h. ratio = trips*DAYS*value*PV / (K + (opex - trips*DAYS*fare)*PV); solved for trips / (K + opex*PV)."""
    return max(h, 0.0) * 1e6 / (DAYS * PV * (value + max(h, 0.0) * tm.URBAN_FARE))


def money(m):
    return f"${m / 1000:.1f}B" if abs(m) >= 1000 else f"${m:,.0f}M"


def per_metro_cutover(P, **kw):
    """{line id: the ratio of a widening in its metro that opens the year it does}."""
    return {p["id"]: highway(metro=p["metro"], opens=p["open"], **kw)["bcr"] for p in P}


def breakeven_elasticity(P, cost, target):
    """The induced-demand elasticity at which the median widening returns `target`."""
    lo, hi = 0.0, 1.0
    for _ in range(30):
        mid = (lo + hi) / 2
        if st.median(per_metro_cutover(P, cost_per_lane_mile=cost, elasticity=mid).values()) > target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def usd(x):
    return f"{'-' if x < 0 else ''}${abs(x):.2f}"


def count(n, noun="line"):
    return f"{n} {noun}{'' if n == 1 else 's'}"


def run():
    """Everything the report quotes."""
    P, _ = lines()
    base_cost = st.median(r["musd_2025"] for r in lane_mile_costs())
    fall = {p["id"]: tm.price(p["open"], p["mode"]) for p in P}
    cases = [   # key, label, highway arguments, scaling of the lines' benefits
        ("base", "Keeps its relief", {}, {}),
        ("low", "Keeps it, at a cheap suburban lane's cost (same congestion: generous)", {"cost_per_lane_mile": HWY_COST_LOW}, {}),
        ("high", "Keeps it, at an urban-core rebuild's cost", {"cost_per_lane_mile": HWY_COST_HIGH}, {}),
        ("worst", "Keeps it, on Texas's worst bottleneck (twice the delay)", {"delay": DELAY_HIGH}, {}),
        ("fall", "Keeps it, and its cost falls by opening year as the lines' does", {"fall": True}, {}),
        ("flat", "Keeps it, and traffic stays at today's (the lines' riders still grow)", {"flat": True}, {}),
        ("usdot", "Keeps it, at USDOT's value of time for both", {"vot": VOT_USDOT}, {"user": VOT_USDOT / VOT}),
        ("half", "Keeps it, and transit's wider benefits are halved", {}, {"carkm": 0.5, "agg": 0.5}),
        ("partial", f"Fills partly (elasticity {ELASTICITY_PARTIAL})", {"elasticity": ELASTICITY_PARTIAL}, {}),
        ("partial_low", "Fills partly, at a cheap suburban lane's cost", {"elasticity": ELASTICITY_PARTIAL, "cost_per_lane_mile": HWY_COST_LOW}, {}),
        ("partial_worst", "Fills partly, on Texas's worst bottleneck", {"elasticity": ELASTICITY_PARTIAL, "delay": DELAY_HIGH}, {}),
        ("law", f"Fills (elasticity {ELASTICITY:.1f}, the fundamental law)", {"elasticity": ELASTICITY}, {}),
        ("law_worst", "Fills, on Texas's worst bottleneck", {"elasticity": ELASTICITY, "delay": DELAY_HIGH}, {}),
        ("law_noext", "Fills, new driving's crashes and emissions not charged", {"elasticity": ELASTICITY, "ext": 0.0}, {}),
        ("law_both", "Same, and the road space transit frees fills too", {"elasticity": ELASTICITY, "ext": 0.0}, {"carkm": 0.0}),
    ]
    res = {}
    for key, lab, hk, tk in cases:
        kw = {"cost_per_lane_mile": base_cost, **{k: v for k, v in hk.items() if k not in ("fall", "flat")}}
        H = {p["id"]: highway(kw["cost_per_lane_mile"])["bcr"] for p in P} if hk.get("flat") else per_metro_cutover(P, **kw)
        if hk.get("fall"):
            H = {k: v / fall[k] for k, v in H.items()}
        value = USER * tk.get("user", 1.0) + CARKM * tk.get("carkm", 1.0) + AGG_T * tk.get("agg", 1.0) * tk.get("user", 1.0)
        res[key] = {"label": lab, "H": H, "h": st.median(H.values()),
                    "above": [p for p in P if line_bcr(p, **tk) >= H[p["id"]]],
                    "trips": breakeven_trips_per_musd(st.median(H.values()), value)}
    return {"P": P, "base_cost": base_cost, "res": res, "total": sum(p["capital"] for p in P),
            "together": together(P), "tie": breakeven_elasticity(P, base_cost, together(P)),
            "dfw": dfw_bcr()}


def report(R=None):
    R = R or run()
    P, res, base_cost, total = R["P"], R["res"], R["base_cost"], R["total"]
    b, part, law, noext = res["base"], res["partial"], res["law"], res["law_noext"]
    cap = lambda group: sum(p["capital"] for p in group)  # noqa: E731
    by_mode = {m: [p for p in P if p["mode"] == m] for m in MODES if any(p["mode"] == m for p in P)}
    med = st.median(p["bcr"] for p in P)
    lane_cap = LANE_VPH * OCC
    L = []
    A = L.append
    A("# Highway cutover: when is a transit dollar worth less than a dollar on widening?")
    A("")
    A("*Generated by `python study/highway_cutover.py` from `docs/data/timeline.json` (expected growth).* **Directional only.** "
      f"One representative widened Texas urban freeway against the plan's {len(P)} metro lines outside Dallas-Fort Worth, valued "
      "the way `study/timing.py` values a line. There is no network model of the highway: a delay curve on one segment, with "
      "and without new traffic. First written in November 2026 for an earlier, larger plan; redone for this one in December.")
    A("")
    A("## Short answer")
    A("")
    A(f"- **It turns on whether a new lane fills up.** If it keeps its relief for 50 years, a widening returns about "
      f"${b['h']:.2f} per dollar and the plan's metro lines together ${R['together']:.2f}: the highway wins, and only "
      f"{len(b['above'])} of {len(P)} lines ({cap(b['above']) / total:.0%} of the capital) beat it.")
    A(f"- **If it fills up again, transit usually wins.** Partly (elasticity {ELASTICITY_PARTIAL}), the widening returns ${part['h']:.2f} and "
      f"{'every line beats' if len(part['above']) == len(P) else count(len(part['above'])) + ' beat'} it. Fully, as US metros' "
      f"record says (Duranton & Turner 2011: driving rises about one for one with lanes), the time saved is gone within a decade "
      f"and the extra crashes and emissions cost more than it was worth: {usd(law['h'])}, or {usd(noext['h'])} without charging "
      "for them.")
    cheap, jam = res["partial_low"], res["partial_worst"]
    A(f"- **Two exceptions, if it fills only partly:** a cheap suburban lane (${HWY_COST_LOW:.0f}M a mile, not ${base_cost:.0f}M) "
      f"returns {usd(cheap['h'])}, and a lane on Texas's worst bottleneck {usd(jam['h'])}. Only {len(cheap['above'])} and "
      f"{len(jam['above'])} of the {len(P)} lines beat those. If they fill completely, every line does.")
    A(f"- **At a typical cost, the tipping point is an elasticity of about {R['tie']:.2f}.** Above it, meaning 10% more lanes bring at least "
      f"{R['tie'] * 10:.1f}% more driving, the plan's lines as a group return more than the widening. Published long-run "
      "estimates run from 0.6 to 1.0 (Handy & Boarnet 2014).")
    A("- **Capacity isn't the argument.** At the plan's headways a metro line has room for about "
      f"{60 / CFG['modes']['metro']['default_headway_min'] * CFG['modes']['metro']['vehicle_capacity'] / lane_cap:.0f} freeway lanes "
      "of people and a BRT line for a third of one, and a dollar of lane carries several times the passenger-km of a dollar of "
      "line (table 2). Transit's case is what each new rider is worth, and that a lane's relief doesn't last.")
    A(f"- **Beating a highway isn't the same as paying for itself.** {sum(p['bcr'] >= 1 for p in P)} of {len(P)} lines "
      f"return what they cost; the median returns ${med:.2f}.")
    A("")

    A("## 1. What a dollar buys: capital and capacity")
    A("")
    A("**Freeway lane-miles in Texas.** Whole-project cost over the through lanes added (both directions), so it "
      "includes the interchanges, drainage, frontage and right of way a lane needs in practice; indexed to 2025 with "
      "FHWA's National Highway Construction Cost Index (approximate levels, which roughly doubled 2020-2024).")
    A("")
    A("| Project | Cost as reported | Year | Lane-miles added | $M per lane-mile (nominal) | $M per lane-mile (2025) | Notes |")
    A("|---|---|---|---|---|---|---|")
    for r in lane_mile_costs():
        A(f"| {r['name']} | {money(r['cost'])} | {r['year']} | {r['lane_miles']:.0f} | {r['nominal']:.0f} | "
          f"{r['musd_2025']:.0f} | {r['note']} |")
    A("")
    A(f"Used here: **${base_cost:.0f}M per lane-mile** (the median, ${base_cost / MILE_KM:.0f}M per lane-km), "
      f"${HWY_COST_LOW:.0f}M for a cheap suburban add-a-lane and ${HWY_COST_HIGH:.0f}M for an urban-core rebuild. "
      "Maintenance is left out (favours highways).")
    A("")
    A(f"**Capacity, one direction.** A freeway lane: {LANE_VPH:,} vehicles an hour x {OCC} people = "
      f"**{lane_cap:,.0f} people an hour**. A line: vehicles an hour at its headway x vehicle capacity "
      "(`vendor/dfw-transit/config.json` modes). A line's capital per km covers both directions, so the freeway's is one "
      "lane each way. The lines' capital is at the prices of the year each opens.")
    A("")
    A("| | Capital per route-km (median) | People an hour each way, at the plan's headway | Same, at a short headway | Freeway lanes equivalent (plan's headway) | $M per km per 1,000 people an hour |")
    A("|---|---|---|---|---|---|")
    A(f"| Freeway, +1 lane each way | ${2 * base_cost / MILE_KM:.0f}M | {lane_cap:,.0f} | {lane_cap:,.0f} | 1.0 | "
      f"{2 * base_cost / MILE_KM / lane_cap * 1000:.1f} |")
    for m, group in by_mode.items():
        mc = CFG["modes"][m]
        hw = mc["default_headway_min"]
        c = 60 / hw * mc["vehicle_capacity"]
        ck = st.median(p["capital"] / p["km"] for p in group)
        A(f"| {MODE_NAME[m]} (every {hw:g} min; {MAX_HEADWAY[m]:g} min) | ${ck:.0f}M | {c:,.0f} | "
          f"{60 / MAX_HEADWAY[m] * mc['vehicle_capacity']:,.0f} | {c / lane_cap:.1f} | {ck / c * 1000:.1f} |")
    A("")
    A("Rail's advantage is headroom: more trains cost operating money, not new right of way.")
    A("")

    A("## 2. But capacity isn't use: passenger-km a day per $M of capital")
    A("")
    lane_pkm = AADT / (2 * LANES_PER_DIRECTION) * OCC          # per lane-km a day
    lane_per_musd = lane_pkm / (base_cost / MILE_KM)
    A(f"A Texas urban freeway lane carries about {AADT / (2 * LANES_PER_DIRECTION):,.0f} vehicles a day "
      f"({AADT:,} on 4 + 4 lanes), {lane_pkm:,.0f} passenger-km per lane-km: **{lane_per_musd:,.0f} passenger-km a "
      f"day per $M**. The plan's lines carry their new daily trips in 2050 x {TRIP_KM} km:")
    A("")
    A("| Mode | Lines | Best | Median | Weakest | New daily trips per $M capital (median) |")
    A("|---|---|---|---|---|---|")
    pkm = lambda p: p["trips_day"] * TRIP_KM / p["capital"]  # noqa: E731
    for name, group in [(MODE_NAME[m], g) for m, g in by_mode.items()] + [("All metro lines", P)]:
        q = [pkm(p) for p in group]
        A(f"| {name} | {len(q)} | {max(q):,.0f} | {st.median(q):,.0f} | {min(q):,.0f} | "
          f"{st.median(p['trips_day'] / p['capital'] for p in group):.1f} |")
    A("")
    A(f"The median line carries {st.median(map(pkm, P)) / lane_per_musd:.0%} of a lane's passenger-km per dollar. But the two "
      "numbers don't mean the same thing. The line's are *new* transit trips, mostly out of cars, each worth "
      f"${USER:.0f} to its rider and ${USER + CARKM + AGG_T:.0f} with the wider benefits. The lane's are mostly trips that were "
      "already being made: if it doesn't fill, the same drivers a little faster; if it does, new trips worth barely more than "
      "they cost the driver, at the old speed. Houston's Katy Freeway, widened to 18-26 lanes for $2.8B by 2008, had peak "
      "travel times 30-55% longer in 2014 than in 2011 (City Observatory, from TranStar data).")
    A("")

    A("## 3. The cutover")
    A("")
    h0 = highway(base_cost)
    grow = st.median(sum(n / 1.03 ** t for t, n in enumerate(traffic(p["metro"], p["open"]), 1)) / PV for p in P)
    A(f"**The widening.** A 4 + 4 lane freeway, {AADT:,} vehicles a day, {DELAY_MIN_PER_MILE} minutes of delay per "
      f"vehicle-mile averaged over the day ({h0['person_h']:,.0f} person-hours a mile a year, a Texas Top 100 congested "
      f"segment). One more lane each way is +25% capacity; on a BPR curve (delay ~ (volume/capacity)^{BPR_POWER}) that "
      f"removes {1 - (1 / 1.25) ** BPR_POWER:.0%} of the delay. At the plan's value of time (${VOT:.0f}/h) plus 20% "
      f"agglomeration, as transit gets, that is ${h0['year1']:.2f}M a lane-mile a year on today's traffic. Traffic then grows "
      f"with the metro's people, as the lines' riders do ({grow:.2f} times today's over its 50 years, at the median), and "
      f"{BUILD_YEARS} years of building carry interest. New traffic (elasticity e, phased in over {RAMP_YEARS} years) takes "
      f"back the saving, gets the rule of half for its own drivers, and adds ${EXT_NONCONG:.2f} of crashes and emissions per "
      "vehicle-km (`texas/benefits.json`; its congestion is already in the delay curve).")
    A("")
    A(f"**The line.** `study/timing.py`'s ratio, unchanged: ${USER:.0f} a new trip to the rider, ${CARKM:.2f} of driving avoided, "
      f"${AGG_T:.2f} of agglomeration, fares and operating cost, over the 50 years from its opening. Each line is set against a "
      "widening in its own metro that opens the same year.")
    A("")
    A("| The new lane | It returns, per dollar (median) | New daily trips a line needs to match it, per $M | Lines that beat it | Their capital |")
    A("|---|---|---|---|---|")
    for r in res.values():
        A(f"| {r['label']} | {r['h']:.2f} | {r['trips']:.1f} | {len(r['above'])} of {len(P)} | {money(cap(r['above']))} "
          f"({cap(r['above']) / total:.0%}) |")
    A("")
    A("Trips are the average over a line's first 50 years, per $M of whole-life cost (capital with interest, and 50 years of "
      f"operating). To return what it costs, a line needs {breakeven_trips_per_musd(1.0, USER + CARKM + AGG_T):.1f}. The lines' own "
      "capital falls 25% by 2055, as in DFW Transit's plan; the case with a falling highway cost gives the lane the same.")
    A("")

    A("### By mode and metro")
    A("")
    A("| | Lines | Capital | Returns together | Best / median / weakest | Beat a lane that keeps its relief | Beat one that fills partly |")
    A("|---|---|---|---|---|---|---|")
    metros = {}
    for p in P:
        metros.setdefault(p["metro_name"], []).append(p)
    ab, ap = ({p["id"] for p in r["above"]} for r in (b, part))
    for name, g in [(MODE_NAME[m], g) for m, g in by_mode.items()] + sorted(metros.items(), key=lambda kv: -cap(kv[1])) + [("**All metro lines**", P)]:
        rs = [p["bcr"] for p in g]
        A(f"| {name} | {len(g)} | {money(cap(g))} | {together(g):.2f} | {max(rs):.2f} / {st.median(rs):.2f} / {min(rs):.2f} | "
          f"{sum(p['id'] in ab for p in g)} | {sum(p['id'] in ap for p in g)} |")
    A("")
    A(f"Dallas-Fort Worth's own plan, valued as one stream against today's network, returns about {R['dfw']:.2f}: "
      f"{'above' if R['dfw'] >= b['h'] else 'below'} a lane that keeps its relief, {'above' if R['dfw'] >= part['h'] else 'below'} one "
      "that fills partly. Its trips include what its parking prices and building near stations bring. High-speed and "
      "conventional rail compete with rural interstates, where a lane is cheaper but relieves little; they aren't compared here.")
    A("")

    A("## 4. The strongest and weakest lines")
    A("")
    srt = sorted(P, key=lambda p: -p["bcr"])

    def table(group):
        A("| Line | Opens | Capital | New daily trips (2050) | Returns | A lane that keeps its relief | One that fills partly |")
        A("|---|---|---|---|---|---|---|")
        for p in group:
            A(f"| {p['metro_name'].split('-')[0]}: {p['name']} | {p['open']} | {money(p['capital'])} | {p['trips_day']:,.0f} | {p['bcr']:.2f} | "
              f"{b['H'][p['id']]:.2f} | {part['H'][p['id']]:.2f} |")
        A("")
    A("**Beat even a lane that keeps its relief:**")
    A("")
    table([p for p in srt if p["id"] in ab])
    A("**The weakest ten:**")
    A("")
    table(srt[-10:][::-1])
    A("Small metros' freeways are less congested than the Top 100 segment assumed here, so a widening there is worth less than "
      "shown, which helps their lines.")
    A("")

    A("## What this leaves out")
    A("")
    A("- One segment, not a network: no bottleneck shifting downstream (which lowers the highway's gain), no relief "
      "on parallel roads (which raises it), no reliability or vehicle operating savings (raises it a little).")
    A("- Hours of delay grow in step with traffic. Without peaks spreading they would grow faster, which raises what a lane "
      "that keeps its relief is worth.")
    A("- Transit's car-km benefits ($0.25 a km) assume the road space it frees stays free. The fundamental law says it "
      "refills too (Duranton & Turner find transit doesn't lower driving), hence the last case.")
    A("- Managed (tolled or HOV) lanes, which most of the projects above are, can hold speeds with pricing and resist "
      "new traffic better than free lanes: closer to the lane that keeps its relief.")
    A("- Congestion pricing would beat both on congestion; neither the plan nor this note models it.")
    A("- The project costs and the research below were gathered in November 2026 and not looked up again for this version.")
    A("")
    A("## Sources")
    A("")
    A("- Duranton, G. and Turner, M. (2011), The Fundamental Law of Road Congestion: Evidence from US Cities, "
      "*American Economic Review* 101(6): 2616-52. https://economics.brown.edu/sites/g/files/dprerj726/files/news/Duranton_Turner_AER_2011.pdf")
    A("- Handy, S. and Boarnet, M. (2014), Impact of Highway Capacity and Induced Travel on Passenger Vehicle Use and "
      "Greenhouse Gas Emissions, policy brief and technical background for the California Air Resources Board. "
      "https://ww2.arb.ca.gov/sites/default/files/2020-06/Impact_of_Highway_Capacity_and_Induced_Travel_on_Passenger_Vehicle_Use_and_Greenhouse_Gas_Emissions_Technical_Background_Document.pdf")
    A("- TxDOT Mobility35 FAQ (Capital Express North $606M, South $548M, Central). https://www.txdot.gov/mobility35/about/faq.html ; "
      "TxDOT Texas Clear Lanes, Austin projects (Central $4.5B). https://www.txdot.gov/texasclearlanes/projects/austin.html ; "
      "Construction Equipment Guide, TxDOT starts $5.6B I-35 Capital Express Central. https://www.constructionequipmentguide.com/txdot-starts-56b-i-35-capital-express-central-road-project/66727")
    A("- NHHIP: Construction Dive (2024), I-45 Houston groundbreaking. https://www.constructiondive.com/news/i-45-houston-groundbreaking-flooding/730555/ ; "
      "Equipment World, TxDOT begins $13B overhaul of I-45. https://www.equipmentworld.com/roadbuilding/article/15707597/texas-dot-begins-13b-overhaul-of-i45-in-houston")
    A("- Katy Freeway: FHWA project profile https://www.fhwa.dot.gov/ipd/project_profiles/tx_katy_freeway.aspx ; "
      "H-GAC 2008 progress report https://h-gac.com/getmedia/c423bcbf-db09-4e49-9da3-e55f10e5db02/2008_progress_report ; "
      "City Observatory, Reducing congestion: Katy didn't (2015) https://cityobservatory.org/reducing-congestion-katy-didnt-2/")
    A("- LBJ Express: FHWA project profile ($2,645M, 13 miles). https://www.fhwa.dot.gov/ipd/project_profiles/tx_lbj_express.aspx")
    A("- FHWA National Highway Construction Cost Index https://www.fhwa.dot.gov/policy/otps/nhcci ; Eno Center, NHCCI "
      "tables (2024: ~70% above end-2020). https://enotrans.org/article/highway-construction-costs-dropped-slightly-in-spring-2024/")
    A("- TTI / TxDOT, Texas' Top 100 Congested Road Segments (person-hours of delay per mile). "
      "https://mobility.tamu.edu/project/texas-most-congested-roadways ; https://www.txdot.gov/projects/planning/top-100-congested-road-segments.html")
    A("- I-35 Austin traffic: TTI (180,000 a day, US 183 - SH 71) https://tti.tamu.edu/tag/traffic-modeling ; "
      "TxDOT fact sheet via Pulice (244,450 in 2018) https://www.pulice.com/news/highways/2025/i-35-capital-express-north-project-to-meet-austins-growing-population")
    A("- Highway Capacity Manual freeway lane capacity (2,250-2,400 passenger cars an hour at base conditions; HCM 2010).")
    A("- USDOT, Revised Departmental Guidance on Valuation of Travel Time (2016): local all-purpose $13.45/h (2014 $). "
      "https://www.transportation.gov/office-policy/transportation-policy/revised-departmental-guidance-valuation-travel-time-economic")
    A("")
    return "\n".join(L)


def main():
    R = run()
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(report(R))
    print(f"wrote {OUT}")
    for key, r in R["res"].items():
        print(f"  {key:9s} lane returns {r['h']:.2f}; lines above {len(r['above'])}")


if __name__ == "__main__":
    main()
