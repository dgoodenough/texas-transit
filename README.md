# Texas Transit

**[Read the story →](https://dgoodenough.github.io/texas-transit/)** ·
[the plan, year by year](https://dgoodenough.github.io/texas-transit/plan.html) ·
[the map and trip planner](https://dgoodenough.github.io/texas-transit/map.html)

What if all of Texas built transit like Dallas-Fort Worth? This is a hypothetical statewide plan:
high-speed rail across the Texas Triangle, urban systems in the metros, conventional rail to
neighbouring states, and air travel modelled alongside. Speculative, not an official plan.

It is the statewide sibling of [DFW Transit](https://github.com/dgoodenough/dfw-transit),
which stays its own site. This repo reuses that project's model code: the demand model
(`dfwt/`) and the from-scratch network generator for any US metro (`metro/`).

## What it finds

<!-- results: written by study/plan_record.py -->

At DFW Transit's spending rate per resident, $9.0B a year to 2100 builds 16 high-speed corridors, 7 conventional rail routes and 73 metro lines outside Dallas-Fort Worth. 9 of the 96 projects return more than they cost.

| Layer | Projects | Built by 2100 | Benefit per $1 of cost | Return $1 or more |
|---|---|---|---|---|
| Metro rail and BRT outside Dallas-Fort Worth | 73 | $110.1B | $0.69 | 9 |
| High-speed rail | 16 | $429.3B | $0.33 | 0 |
| Conventional trains | 7 | $14.1B | $0.12 | 0 |

Best ratio first, the plan's main schedule (every figure is from the last run):

| | 2050 | 2100 |
|---|---|---|
| New daily transit trips in the metros, Dallas-Fort Worth included | 1.76M | 3.96M |
| Intercity rail trips a year | 27.1M | 70.6M |
| Running cost not covered by fares, a year | $3.7B | $7.6B |

- **High-speed rail:** 16 of 16 corridors open by 2100. The first four:

| Corridor | Opens | Capital | Trips a year (2050 travel) | Back per dollar |
|---|---|---|---|---|
| Texas Central: Dallas - Brazos Valley - Houston | 2033 | $34.5B | 9.3M | 0.68 |
| I-10: Houston - Columbus - Seguin - San Antonio | 2035 | $29.4B | 7.5M | 0.67 |
| I-35 north: Dallas - Waco - Temple - Austin | 2042 | $29.3B | 6.6M | 0.63 |
| I-35 south: Austin - San Marcos - San Antonio | 2047 | $15.8B | 3.6M | 0.64 |

- **Metros outside Dallas-Fort Worth:** 73 lines, 73 of them open by 2100, $110.1B in the prices of the years they open.
- **Commutes by transit with every line built, 2100:** Houston 6.1%, San Antonio 8.0%, Austin 10.3%, El Paso 7.4%.
- **Best case**, if every county keeps growing on its own trend (63.6M Texans in 2100): 5.27M daily metro trips and 95M intercity trips a year in 2100; Dallas-Houston returns $0.78 per dollar; 24 of 96 projects pay for themselves. It's the Growth switch on the site; [`study/best_case.md`](study/best_case.md) compares the two.

<!-- /results -->

The December 2026 review ([`study/review.md`](study/review.md)) lists what was changed to get here, and why most returns came down.

- **Interstate rail** ([`study/interstate_rail.md`](study/interstate_rail.md)): at four trains a day, I-20 (Dallas -
  Shreveport - Jackson, 0.60M new trips a year for $2.6B) and the Sunset route (Houston - New Orleans, 0.50M for
  $2.1B) lead. All seven routes together are $14B of capital and run about $330M a year more than fares bring in.
  On the same routes, high-speed rail carries four to seventeen times the riders, at 25-75% of the riders per
  dollar of capital.
- **The branches need money of their own.** Brownsville, Laredo, Lubbock and Amarillo, El Paso and Oklahoma City
  all open by 2069 with cheaper delivery and a ring-fenced program, against 2100 without
  ([`study/hsr_buildout.md`](study/hsr_buildout.md)).

## Texas at a glance (2020 Census, 2023 OMB metro definitions)

- 26 metropolitan areas. The big four hold 67% of the state: Dallas-Fort Worth 7.64M,
  Houston 7.15M, San Antonio 2.56M, Austin 2.28M. Next: McAllen 0.87M, El Paso 0.87M,
  Killeen-Temple 0.48M, Corpus Christi 0.45M, Brownsville 0.42M, Beaumont 0.40M.
- 2.9M people live outside metro areas.
- Straight-line distances between the big four are high-speed rail distances: Dallas-Houston
  370 km, Dallas-Austin 290, Austin-San Antonio 120, Houston-San Antonio 300, Houston-Austin 230.
  El Paso is 800-1,100 km from all of them.

`python study/size_texas.py` reproduces these numbers from Census files.

## Key decisions

- **One budget, at DFW's rate.** $2.3B a year for 7.47M people is about $308 per resident per year (2025 dollars).
  For Texas's 29.15M residents (2020) that is about **$9.0B a year, roughly $670B over 2025-2100**. Every project,
  urban or intercity, competes under that flat budget; how much goes to high-speed rail versus metro systems is an
  output, not an input.
- **Everything is valued the same way.** Travellers' gain from the logit models, plus wider benefits
  (`texas/benefits.json`: congestion, crashes and emissions for each car-km off the road and air passenger-km out of
  the sky, and agglomeration), plus fares minus operating cost, over capital plus the operating deficit, across 50
  years at 3%, with interest while a line is being built. Projects go best ratio first, in the order a search over the
  schedule finds best, with those returning at least half their cost ahead of weaker ones, and the budget is spent whether or not a ratio reaches 1.
- **Three schedules, not one.** *Best ratio first* builds whatever returns the most next. *Metros first* gives each
  metro its own budget stream and builds the metros decades sooner. *The whole map* builds the high-speed branches
  decades sooner, with cheaper delivery and a ring-fenced Connectivity Program.
- **BRT goes where people are.** Generated BRT follows streets lined with people and jobs, not highways (DFW Transit's
  street profile, `study/brt_streets.md`): 2% of BRT km on highways or their frontage roads, down from 13%, and 2.57M
  people + jobs within 400 m of a BRT line, up from 2.33M.
- **Land near stations helps pay.** A Tax Increment Reinvestment Zone plus a Public Improvement District, borrowed
  against when a line opens, pays about 22% of the urban lines' capital.

## How it works

### The model: three layers

1. **Urban.** DFW keeps its hand-built plan. The other metros use DFW Transit's network generator
   (`python -m metro generate <id>`), driven from this repo (`urban/`); McAllen and Brownsville are planned together
   as the Rio Grande Valley. Each metro's ridership constant comes from its own transit use: Houston's is fitted to
   NTD rail and BRT riders, and the rest are set from their ACS transit commute share (table B08301). Construction
   costs are still DFW's.
2. **Intercity.** Trips between NextGen zones, by purpose (business, personal), with a pivot-point nested logit (air
   and rail in one nest) on door-to-door time, cost and frequency; each county uses its own nearest station
   (`texas/intercity.py`, parameters in `texas/intercity.json`). Calibrated to today's travel:
   - long-distance person trips: FHWA NextGen NHTS origin-destination data;
   - air: the airline ticket sample (DB1B), by city pair;
   - road: TxDOT traffic counts on the intercity corridors.

   Flights come out of the same choice: the model reports the air trips high-speed rail
   replaces and what that does to flights between Texas airports.
3. **Interstate.** Conventional trains, two or four a day at up to 79 mph on upgraded freight track, on seven
   corridors: Oklahoma City, on to Kansas City, Shreveport and Jackson, Little Rock and Memphis, New Orleans,
   Albuquerque, and Monterrey via Laredo (`texas/conventional.py`). Calibrated to the Heartland Flyer's 80,000 riders
   a year (Amtrak FY2024).

### The studies, in the order they were done

| Study | What it covers |
|---|---|
| `data/README.md` | The inputs: county zones, LODES county commutes, airline city-pair passengers, TxDOT corridor counts and NextGen NHTS long-distance trips |
| `study/hsr_first_look.md` | An early look, out of date: with today's travel, Texas Central carries about 4.9M trips a year (Dallas - Houston 1.6M of them) and a Texas Triangle about 22M |
| `study/hsr_options.md` | The corridors (`texas/hsr.py`) ranked by new riders per dollar in 2050, with trend growth (`tools/build_growth.py`, scaled so the country adds up to the Census projection), induced trips, and trains added where seats run short |
| `study/hsr_houston_west.md` | At flat unit costs, one line Houston - Austin - San Antonio beat a wye, the I-10 line and the T-Bone per dollar; splitting trains at a junction halves each branch's frequency. With costs by context, `hsr_options.md` now ranks the I-10 line first |
| `study/urban_metros.md` | A generated rail and BRT network for each other metro, with its growth, station-area land use, policies and shares in 2050 and 2100 |
| `study/interstate_rail.md` | The seven conventional corridors, and high-speed rail on the same routes |
| `study/timing.md` | One statewide plan under one budget. DFW runs its 2 million riders plan on its own timetable (`tools/build_dfw.py`); what it doesn't spend goes to the rest of the state |
| `study/metro_potential.md`, `study/houston_policies.md` | How much of DFW's transit share each metro's layout allows. Build-out mode (DFW Transit's generator, `--buildout`) lets Austin and San Antonio grow networks their layout can carry: with DFW's policies, 5.2% and 4.2% of commutes on today's land use, against DFW's 3.2% under the same treatment. The plan uses it for those two metros |
| `study/hsr_buildout.md` | What it would take to build every high-speed corridor: a cabinet session (five memos in `study/cabinet/`: finance, infrastructure costs, land use and demand, network design and the line router, and an audit of the model) and a phased plan of work. The people are personas. Its opening section, "Where the plan stands", is generated from the model |
| `study/decade_review.md` | The Auditor's gates applied decade by decade (observed riders, once there are any, go in `data/observed/ridership.csv`) |
| `study/highway_cutover.md` | Metro lines against widening a freeway: a lane that keeps its relief beats most of them, a typical one that fills with new traffic loses to all of them |
| `study/router.md` | How the generated metro networks read to a rider |
| `study/second_session.md`, `study/third_session.md` | The cabinet back with the metros' transit planners, reviewing the whole plan. In the second, everyone files a fight, a big swing and a number they don't believe, and the governor answers all 26 items (adopt, test or reject) |

High-speed lines are drawn along Texas Central's corridor and NCTCOG's I-30 alignment where proposals exist, along the
named highways elsewhere (`texas/hsr_alignments.json`). The high-speed stations meet DFW's network on foot: Dallas
beside Union Station, Fort Worth at Fort Worth Central.

### The site

`docs/` is the website, served by GitHub Pages from the `main` branch, in DFW Transit's style
(`study/site_parity.md`), tidied after a usability review by designers and residents
(`study/site_review.md`). Every page opens in 2050 and shares one bar of links:

- `index.html`: the story, its numbers read from the model's data
- `plan.html`: the plan by year (the dashboard: the three schedules, the levers, every metro)
- `map.html`: the statewide map, with a line panel, station pages and a **trip planner** between any two
  high-speed stations in any year and schedule, handing over to the metro maps
- `metros/<id>.html`: DFW Transit's own map page for each big metro (line and station pages, a door-to-door
  trip planner, data layers, a diagram), on the metro's own model

### Set up and test

`dfw-transit` is a git submodule at `vendor/dfw-transit`; scripts put it on the Python path.

```
git submodule update --init
pip install -r vendor/dfw-transit/requirements.txt
python -m unittest discover -s tests
```

### Rebuild after a model run

In this order (`build_site.py` runs twice, because the second run links the metro pages):

```
python study/metro_values.py    # only if a metro's lines, growth or costs changed
python tools/build_dfw.py       # only if DFW's plan changed
python study/timing.py
python study/decade_review.py
python study/plan_record.py
python study/highway_cutover.py
python tools/build_site.py
python tools/build_metro_maps.py
python tools/build_state_map.py
python tools/build_metro_pages.py
python tools/build_trip_planner.py
python tools/build_site.py
```

The best case (the site's Growth switch) is a second run on the unscaled county trends:

```
python study/metro_values.py --best          # only if a metro's lines, growth or costs changed
TEXAS_GROWTH=best python tools/build_dfw.py  # only if DFW's plan changed
TEXAS_GROWTH=best python study/timing.py
TEXAS_GROWTH=best python tools/build_metro_pages.py
TEXAS_GROWTH=best python tools/build_trip_planner.py
python study/best_case.py                    # then study/plan_record.py again
```

Names come from DFW Transit's `metro/names.py` (hand fixes in `urban/names/<id>/`); each metro's editable tables
(`stages.csv`, `service.csv`) and validation report from `python tools/metro_tables.py`.

### Rebuild the metro networks

The urban layer runs DFW Transit's `metro` package with `METRO_HOME=urban`, so the registry (`urban/metros.json`),
inputs (`urban/data/metros/<id>/`) and networks (`urban/generated/<id>/`) live here:

```
python tools/build_metro_registry.py
python tools/fetch_transit_use.py
(cd vendor/dfw-transit && for id in houston austin ...; do METRO_HOME=../../urban python -m metro fetch $id; done)
python study/urban_metros.py calibrate && python study/urban_metros.py generate && python study/urban_metros.py summary
```

## Data and caveats

Every input, its source and the script that fetches it is listed in [`data/README.md`](data/README.md).

- **Running it isn't paid for.** By 2100 the network costs billions a year more to operate than fares bring in (above), and the
  budget covers only capital.
- **Infrequent rail is overrated.** At its constant the model puts 16,000 riders a day on Austin's Red Line, and NTD
  counts 1,600.
- **Growth follows county trends, scaled so the country adds up to the Census projection** (Texas 39M in 2050, 47M in 2100).
- **Some interstate riders are missing.** Kansas City, Memphis and Albuquerque add little, because the data only has
  trips with a Texas end. Monterrey (0.17M trips a year) is a gravity estimate past the border.

## License

[MIT](LICENSE). Covers the code and my own network data, not the third-party datasets or basemaps.
