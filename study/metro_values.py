"""What each metro line is worth on top of the lines already open (study/review.md, items 1-4).

    python study/metro_values.py [ids] [--procs N]      -> urban/generated/<id>/values.csv, and summary.json's runs
    python study/metro_values.py --prune [ids]          -> also adds the lines not worth keeping to urban/drop_lines.json

    python study/metro_values.py --best [ids]           -> values_best.csv and summary_best.json: the same lines, order and
                                                           costs, with riders on the best case's growth (texas/case.py)

The networks are the generator's (urban/generated/); this doesn't redraw them. For each metro, with the metro's growth
from urban/metros.json:

  1. the lines in urban/drop_lines.json are taken out of the tables. --prune finds them: one at a time, the line the
     finished network misses least, while it misses fewer than FLOOR daily trips per $M of what only that line costs
     (its own track and stations, and 20 years of running it). Overlap alone is no reason: San Antonio's Red Line runs
     beside a BRT line for most of its way and still brings 12,000 riders of its own;
  2. the rest are put in a building order in which each line meets one that is already open: a line of today's, or an
     earlier one (stations within MEET_M). Among those that do, the best value per $M first. A line that never meets
     another waits until the rest are placed;
  3. each line is valued as the daily trips it adds in 2050 to the lines before it (every value on one land use, the
     finished network's), and charged for the track and platforms the lines before it didn't build. Trips add up to
     the network's, and so does the cost: before, lines sharing a trunk each paid for it, about $21B twice over.

The local buses the policies call for (every 15 minutes in Houston, San Antonio, Austin and El Paso) are counted as
bus-hours, the 15-minute grid's less the 30-minute one's, at DFW Transit's cost per bus-hour: before, they were priced per
rider, about a third of what the agencies' own hours cost (DFW Transit reports/DEEP_REVIEW.md). timing.py shares the cost
among the metro's lines by their riders.

Needs urban/data/metros/<id>/od_tracts.csv (METRO_HOME=urban python -m metro fetch <id>, from vendor/dfw-transit).
"""
import copy
import csv
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "study"))
import urban_metros as um  # noqa: E402  (sets METRO_HOME and the path to vendor/dfw-transit)
from dfwt import config, evaluate  # noqa: E402

GEN = os.path.join(um.HOME, "generated")
YEAR = 2050
MEET_M = 400
FLOOR = um.PLAN_FLOOR   # the line planner's own floor
TABLES = ("lines", "line_stops", "line_segments", "stations", "transfers")
_P = {}


def setup(m):
    """(inputs, config, context) for metro m as the generator ran it: today's constant, then the policies on top."""
    from metro import centers, generate, inputs, model
    gp = generate.params(m["id"], None, bool(m.get("buildout")))
    mt = inputs.load(m["id"])
    if not mt.od_path:
        raise SystemExit(f"{m['id']}: od_tracts.csv is missing (see the top of this file)")
    cp = gp["centers"]
    urban = centers.find(mt, centers.Surface(mt, cp["grid_km"], cp["kernel_km"]), cp)
    centers.classify(mt, urban, cp)
    from metro import anchors
    anchors.apply(mt, urban, m.get("anchors"), cp, lambda *a: None)
    cfg = model.metro_cfg(mt, urban, config.load(), growth=m["growth"])
    if m.get("border"):
        cfg["demand"]["border"] = m["border"]
    with open(os.path.join(GEN, m["id"], "summary.json"), encoding="utf-8") as f:
        cfg["ridership"]["asc"] = json.load(f)["asc"]   # the constant the network was drawn with
    plain = copy.deepcopy(cfg)
    config.merge(cfg, copy.deepcopy(um.policies(m)))
    cfg["ridership"]["asc"] = plain["ridership"]["asc"]
    ctx, _ = model.gravity_od(mt, cfg)
    return mt, cfg, plain, ctx


def read(mid):
    d = os.path.join(GEN, mid)
    return {f"{t}.csv": um.read_csv(os.path.join(d, f"{t}.csv")) for t in TABLES}


def cand_of(notes):
    import re
    x = re.search(r"generated \(([A-Z]\d+)\)", notes or "")
    return x.group(1) if x else None


def prune(mid, tables, cfg, new, opex, procs):
    """{line_id: why} for the lines to take out (see the top of this file)."""
    left, gone = list(new), {}
    name = {r["line_id"]: r["name"] for r in tables["lines.csv"]}
    while len(left) > 1:
        full, *rest = runs([frozenset(left)] + [frozenset(left) - {l} for l in left], procs)
        own = {l: costs(tables, cfg, [x for x in left if x != l] + [l], left)[l] for l in left}
        rate = {l: (full - t) / max(own[l] + 20 * opex[l], 1.0) for l, t in zip(left, rest)}
        worst = min(left, key=lambda l: rate[l])
        if rate[worst] >= FLOOR:
            break
        lost = full - rest[left.index(worst)]
        gone[worst] = f"the network loses {lost:,.0f} daily trips without it, {rate[worst]:.1f} per $M of its own cost (floor {FLOOR})"
        print(f"  {mid}: out {name[worst]}: {gone[worst]}", flush=True)
        left.remove(worst)
    return gone


def drop(mid):
    """Take urban/drop_lines.json's lines out of a metro's tables; candidates.csv keeps them, marked rejected."""
    path = os.path.join(um.HOME, "drop_lines.json")
    todo = json.load(open(path, encoding="utf-8")).get(mid, {}) if os.path.exists(path) else {}
    d = os.path.join(GEN, mid)
    gone = {r["line_id"] for r in um.read_csv(os.path.join(d, "lines.csv")) if cand_of(r["notes"]) in todo}
    if not gone:
        return
    kept = {r["station_id"] for r in um.read_csv(os.path.join(d, "line_stops.csv")) if r["line_id"] not in gone}

    def rewrite(name, keep, change=None):
        p = os.path.join(d, name)
        if not os.path.exists(p):
            return
        with open(p, encoding="utf-8", newline="") as f:
            rd = csv.DictReader(f)
            fields, rows = rd.fieldnames, list(rd)
        rows = [r for r in rows if keep(r)]
        for r in rows if change else []:
            change(r)
        with open(p, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
            w.writeheader()
            w.writerows(rows)

    def reject(r):
        if r["cand_id"] in todo:
            r["status"], r["order"], r["reason"] = "rejected", "", "study/metro_values.py: " + todo[r["cand_id"]]
    for t in ("lines", "line_stops", "line_segments", "stages", "service"):
        rewrite(f"{t}.csv", lambda r: r["line_id"] not in gone)
    rewrite("stations.csv", lambda r: r["station_id"] in kept)
    rewrite("transfers.csv", lambda r: r["station_a"] in kept and r["station_b"] in kept)
    rewrite("names.csv", lambda r: r["id"] not in gone and (r["kind"] != "station" or r["id"] in kept))
    rewrite("candidates.csv", lambda r: True, reject)
    print(f"  {mid}: took out {', '.join(sorted(gone))}")


def meets(tables):
    """{line_id: lines with a station within MEET_M of one of its own}."""
    st = {r["station_id"]: (float(r["lat"]), float(r["lon"])) for r in tables["stations.csv"]}
    of = {}
    for r in tables["line_stops.csv"]:
        of.setdefault(r["line_id"], set()).add(r["station_id"])

    def near(a, b):
        (la, lo), (lb, lp) = st[a], st[b]
        return math.hypot((la - lb) * 111200, (lo - lp) * 111200 * math.cos(math.radians(la))) <= MEET_M
    return {a: {b for b in of if b != a and (of[a] & of[b] or any(near(x, y) for x in of[a] for y in of[b]))} for a in of}


def _run(ids):
    """Daily trips in YEAR with only these new lines (and today's) open."""
    net = copy.copy(_P["net"])
    net.lines = {k: v for k, v in net.lines.items() if k in ids or k in _P["today"]}
    if not net.lines:
        return 0.0
    return evaluate.run_year(_P["ctx"], net, YEAR, want_loads=False, inputs=_P["inputs"])["daily_trips"]


def runs(sets, procs):
    if procs <= 1 or len(sets) < 3:
        return [_run(s) for s in sets]
    import multiprocessing as mp
    with mp.get_context("fork").Pool(procs) as pool:
        return pool.map(_run, sets, chunksize=1)


def costs(tables, cfg, order, only=None):
    """{line_id: $M of track, platforms and garages the lines before it in `order` didn't build}, 2025 prices;
    `only`: leave other new lines out altogether."""
    from metro import output
    rank = {lid: i for i, lid in enumerate(order)}
    t = copy.deepcopy(tables)
    for name in ("line_stops.csv", "line_segments.csv"):
        for r in t[name]:
            if r["line_id"] in rank:
                r["year_opens"] = str(2030 + rank[r["line_id"]])
    c = copy.deepcopy(cfg)
    c.pop("cost_efficiency", None)
    net = output.load_net(t, c, "generated")
    if only is not None:
        net.lines = {k: v for k, v in net.lines.items() if k in only or k in _P["today"]}
    owner = net.track_owner()
    return {lid: net.line_cost_musd(net.lines[lid], owner=owner) for lid in order}


def build_order(new, today, meet, value):
    """The best line first, among those that meet an open line; with no line today, the best line starts."""
    left, open_, out = sorted(new, key=lambda l: -value[l]), set(today), []
    while left:
        ok = [l for l in left if meet[l] & open_] or \
            [l for l in left if meet[l] & set(left)] or left   # nothing meets an open line: start where a neighbour can follow
        out.append(ok[0])
        open_.add(ok[0])
        left.remove(ok[0])
    return out


def futures(mt, cfg, plain, ctx, net, base):
    """{year: the finished network's riders, and today's lines' under the same growth} for um.FUTURE."""
    from metro import model
    fut, oc = {}, cfg["operating"]
    for y in um.FUTURE:
        g = model.run_future(ctx, net, y)
        e = model.run_future(ctx, base, y) if base.lines else {}
        z = ctx.year_inputs(net, y)[0]
        buses = evaluate.feeder_bus_hours(cfg, z, y) - evaluate.feeder_bus_hours(plain, z, y)
        commutes = float(cfg["demand"]["total_commutes"]) * cfg["ridership"]["telework"] * g["jobs"] / float(mt.jobs.sum())
        fut[str(y)] = {"trips": g["daily_trips"], "trips_today_lines": e.get("daily_trips", 0.0), "pop": g["pop"],
                       "jobs": g["jobs"], "share": g["transit_commuters"] / commutes,
                       "share_today_lines": e.get("transit_commuters", 0.0) / commutes,
                       "feeder_opex_musd": max(buses, 0.0) * oc["feeder_usd_per_bus_hour"] / 1e6}
    return fut


def best_case(m, trend, procs):
    """The metro's lines in the order and at the cost values.csv has, with riders on the best case's growth."""
    import build_metro_registry as registry
    from metro import model, output
    mid, d = m["id"], os.path.join(GEN, m["id"])
    with open(os.path.join(d, "summary.json"), encoding="utf-8") as f:
        s = json.load(f)
    rows = um.read_csv(os.path.join(d, "values.csv")) if os.path.exists(os.path.join(d, "values.csv")) else []
    if rows:
        tables = read(mid)
        new = {r["line_id"] for r in rows}
        today = {r["line_id"] for r in tables["lines.csv"]} - new
        mt, cfg, plain, ctx = setup({**m, "growth": registry.growth(m["county_fips"], trend, mid)})
        with model.projection(mt):
            net = model.all_open(output.load_net(tables, cfg, "generated"))
            base = output.load_net({k: ([r for r in v if r.get("line_id") in today] if k.startswith("line") else v)
                                    for k, v in tables.items()}, cfg, "existing")
            _P.update(ctx=ctx, net=net, today=today, inputs=ctx.year_inputs(net, YEAR))
            order = [r["line_id"] for r in sorted(rows, key=lambda r: int(r["order"]))]
            steps = runs([frozenset(order[:i]) for i in range(len(order) + 1)], procs)
            s["future"] = futures(mt, cfg, plain, ctx, net, base)
        adds = {l: steps[i + 1] - steps[i] for i, l in enumerate(order)}
        keep = ("cand_id", "line_id", "name", "order", "trips_added", "capital_added_musd", "opex_musd_yr")
        with open(os.path.join(d, "values_best.csv"), "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=keep, lineterminator="\n")
            w.writeheader()
            w.writerows({**{k: r[k] for k in keep}, "trips_added": round(adds[r["line_id"]])} for r in rows)
        print(f"{mid}: {s['future']['2050']['trips']:,.0f} trips in 2050, {s['future']['2100']['trips']:,.0f} in 2100", flush=True)
    else:   # no lines: only its people, for its share of the budget
        g = registry.growth(m["county_fips"], trend, mid)["regional_pop"]
        for y, v in (s.get("future") or {}).items():
            v["pop"] = v["pop"] * g[y] / m["growth"]["regional_pop"][y]
    with open(os.path.join(d, "summary_best.json"), "w", encoding="utf-8") as f:
        json.dump(s, f, indent=1)


def metro(m, procs, pruning=False):
    from metro import model, output
    mid = m["id"]
    d = os.path.join(GEN, mid)
    drop(mid)
    tables = read(mid)
    cand = {r["line_id"]: cand_of(r["notes"]) for r in tables["lines.csv"]}
    new = [l for l, c in cand.items() if c]
    today = {l for l, c in cand.items() if not c}
    if not new:
        return
    rows = {r["cand_id"]: r for r in um.read_csv(os.path.join(d, "candidates.csv"))}
    mt, cfg, plain, ctx = setup(m)
    with model.projection(mt):
        net = model.all_open(output.load_net(tables, cfg, "generated"))
        base = output.load_net({k: ([r for r in v if r.get("line_id") in today] if k.startswith("line") else v)
                                for k, v in tables.items()}, cfg, "existing")
        inputs = ctx.year_inputs(net, YEAR)
        _P.update(ctx=ctx, net=net, today=today, inputs=inputs)
        meet = meets(tables)
        opex = {l: float(rows[cand[l]]["opex_musd_yr"]) for l in new}
        if pruning:
            path = os.path.join(um.HOME, "drop_lines.json")
            book = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
            out = prune(mid, tables, cfg, new, opex, procs)
            if out:
                book.setdefault(mid, {}).update({cand[l]: why for l, why in out.items()})
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(book, f, indent=1)
                    f.write("\n")
            if out:   # start again without them
                return metro(m, procs)
        c25 = copy.deepcopy(cfg)
        c25.pop("cost_efficiency", None)
        shared = output.load_net(tables, c25, "generated")
        split = {l: shared.shared_cost_musd(shared.lines[l]) for l in new}   # shared track split evenly, for ranking
        none, full, *rest = runs([frozenset(), frozenset(new)] + [frozenset([l]) for l in new] +
                                 [frozenset(new) - {l} for l in new], procs)
        alone = dict(zip(new, (t - none for t in rest[:len(new)])))
        last = dict(zip(new, (full - t for t in rest[len(new):])))
        rate = {l: (alone[l] + last[l]) / 2 / max(split[l] + 20 * opex[l], 1.0) for l in new}
        order = build_order(new, today, meet, rate)
        cost = costs(tables, cfg, order)
        # trips each adds to the ones before it, and the finished network
        steps = [none] + (runs([frozenset(order[:i + 1]) for i in range(len(order) - 1)], procs) if len(order) > 1 else []) + [full]
        adds = {l: steps[i + 1] - steps[i] for i, l in enumerate(order)}
        r26 = model.run_today(ctx, net, base if base.lines else net)
        e26 = model.run_today(ctx, base, base, want_loads=False) if base.lines else None
        fut = futures(mt, cfg, plain, ctx, net, base)
    out = []
    name = {r["line_id"]: r["name"] for r in tables["lines.csv"]}
    for i, l in enumerate(order):
        before = today | set(order[:i])
        out.append({"cand_id": cand[l], "line_id": l, "name": name[l], "order": i + 1,
                    "meets_open": int(bool(meet[l] & before)), "meets_any": int(bool(meet[l])),
                    "trips_alone": round(alone[l]), "trips_added": round(adds[l]), "trips_last": round(last[l]),
                    "capital_added_musd": round(cost[l], 1), "opex_musd_yr": opex[l],
                    "added_per_musd": round(adds[l] / max(cost[l] + 20 * opex[l], 1.0), 2)})
    with open(os.path.join(d, "values.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    p = os.path.join(d, "summary.json")
    s = json.load(open(p, encoding="utf-8"))
    stats = {}
    for l in new:
        q = stats.setdefault(net.lines[l].mode, {"lines": 0, "km": 0.0, "capital_musd": 0.0})
        q["lines"] += 1
        q["km"] += net.lines[l].km
        q["capital_musd"] += cost[l]
    commutes = float(cfg["demand"]["total_commutes"]) * cfg["ridership"]["telework"]
    s.update(lines=len(new), by_mode=stats, capital_musd=sum(cost.values()), opex_new_musd=sum(opex.values()),
             trips=r26["daily_trips"], trips_today=e26["daily_trips"] if e26 else 0.0, boardings=r26["daily_boardings"],
             share=r26["transit_commuters"] / commutes, jobs_45=r26["access_jobs_45"],
             pop_800m=r26["pop_800m"] / max(r26["pop"], 1.0), future=fut, valued="study/metro_values.py")
    for k in ("feeder_opex_musd", "feeder_boardings", "feeder_boardings_today"):
        s.pop(k, None)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(s, f, indent=1)
    print(f"{mid}: {len(new)} lines, ${sum(cost.values()) / 1e3:.1f}B, {fut['2050']['trips']:,.0f} trips in 2050 "
          f"({fut['2050']['trips_today_lines']:,.0f} on today's lines), local buses +${fut['2050']['feeder_opex_musd']:,.0f}M a year", flush=True)


if __name__ == "__main__":
    args = sys.argv[1:]
    procs = 4
    pruning, best = "--prune" in args, "--best" in args
    args = [a for a in args if a not in ("--prune", "--best")]
    if "--procs" in args:
        k = args.index("--procs")
        procs = int(args[k + 1])
        args = args[:k] + args[k + 2:]
    if best:
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import build_metro_registry
        trend = build_metro_registry.county_trend("county_growth_best.csv")
    for m in um.load_registry()["metros"]:
        if (not args or m["id"] in args) and os.path.exists(os.path.join(GEN, m["id"], "lines.csv")):
            best_case(m, trend, procs) if best else metro(m, procs, pruning)
