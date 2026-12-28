# Texas Transit

A hypothetical statewide transit plan for Texas: high-speed rail across the Texas Triangle,
urban systems in every metro, conventional rail to neighbouring states, and air travel
modelled alongside. Speculative, not an official plan.

It is the statewide sibling of [DFW Transit](https://github.com/dgoodenough/dfw-transit),
which stays its own site. This repo reuses that project's model code: the demand model
(`dfwt/`) and the from-scratch network generator for any US metro (`metro/`).

## Budget

The same spending rate as DFW Transit, per resident: $2.3B a year for 7.47M people, or about
$308 per resident per year (2025 dollars). For Texas's 29.15M residents (2020) that is about
**$9.0B a year, roughly $670B over 2025-2100**. Every project, urban or intercity, competes on
riders per dollar under that flat budget, as DFW Transit's 2 million plan does; how much goes to
high-speed rail versus metro systems is an output, not an input.

## Results

<!-- results: written by study/plan_record.py -->
<!-- /results -->

The December 2026 review (`study/review.md`) lists what was changed to get here and why.

## Texas at a glance (2020 Census, 2023 OMB metro definitions)

- 26 metropolitan areas. The big four hold 67% of the state: Dallas-Fort Worth 7.64M,
  Houston 7.15M, San Antonio 2.56M, Austin 2.28M. Next: McAllen 0.87M, El Paso 0.87M,
  Killeen-Temple 0.48M, Corpus Christi 0.45M, Brownsville 0.42M, Beaumont 0.40M.
- 2.9M people live outside metro areas.
- Straight-line distances between the big four are high-speed rail distances: Dallas-Houston
  370 km, Dallas-Austin 290, Austin-San Antonio 120, Houston-San Antonio 300, Houston-Austin 230.
  El Paso is 800-1,100 km from all of them and stays an air market.

`python study/size_texas.py` reproduces these numbers from Census files.

## The model: three layers

1. **Urban.** DFW keeps its hand-built plan. The other 25 metros use DFW Transit's network
   generator (`python -m metro generate <id>`), driven from this repo (`urban/`). Each metro's
   ridership constant comes from its own transit use: Houston's is fitted to NTD rail and BRT
   riders, and the rest are set from their ACS transit commute share (table B08301). Construction
   costs are still DFW's.
2. **Intercity (new, the core).** Counties (254) as zones. Long-distance trips by purpose
   (business, personal), with a mode choice among car, air, high-speed rail, conventional rail
   and intercity bus on door-to-door time, cost and frequency. Calibrated to today's travel:
   - long-distance person trips: FHWA NextGen NHTS origin-destination data;
   - air: BTS airline ticket sample (DB1B) and segment data (T-100), e.g. Dallas-Houston;
   - road: TxDOT traffic counts on I-45, I-35, I-10.
   Flights come out of the same choice: the model reports the air trips high-speed rail
   replaces and what that does to flights between Texas airports.
3. **Interstate (new, high level).** Conventional rail corridors with simple service patterns to
   Oklahoma City (and on to Kansas City), Shreveport and Little Rock/Memphis, New Orleans,
   Albuquerque, and Monterrey via Laredo.

## Plan of work

1. **Inputs and today's travel.** County zones with population and jobs; reproduce today's
   intercity flows (air, road) closely enough to trust comparisons. The inputs are gathered
   (`data/README.md`): county zones, LODES county commutes, airline city-pair passengers, TxDOT
   corridor counts and NextGen NHTS long-distance trips.
2. **Intercity demand model** (`texas/intercity.py`, parameters in `texas/intercity.json`): today's
   trips between NextGen zones as the base, a pivot-point nested logit (air and rail in one nest)
   for new rail; each county uses its own nearest station. Only car trips of 50 miles or more count
   between neighbouring metros. An early look, on today's travel and before the model was finished, is in
   `study/hsr_first_look.md`; its numbers are out of date.
3. **High-speed rail options** (`texas/hsr.py`, `study/hsr_options.md`): 16 corridors ranked by new
   riders per dollar in 2050. Each county grows on its own 2010-2020 trend, scaled so the country adds
   up to the Census Bureau's projection (`tools/build_growth.py`). Trains are added where the timetable
   has too few seats, and building costs carry interest until a line opens.
   Houston west (`study/hsr_houston_west.md`): one line Houston - Austin - San Antonio beats a wye,
   the I-10 line and the T-Bone per dollar; splitting trains at a junction halves each branch's
   frequency and costs more riders than the shorter route wins.
4. **Urban systems** (`study/urban_metros.py`, `study/urban_metros.md`): a generated rail and BRT
   network for each of the other 24 metros at DFW's rate per resident. `study/metro_values.py` then
   takes out the lines that add too little to the finished network, puts the rest in an order where each
   meets a line already open, and charges shared track once. Twelve metros get no line, because nothing
   there is dense enough for rail or BRT. One check is a warning: at its constant the model puts 16,000 riders a day on
   Austin's Red Line, and NTD counts 1,600, so infrequent rail is overrated.
5. **Interstate rail** (`texas/conventional.py`, `study/interstate_rail.md`): conventional trains,
   two or four a day at up to 79 mph on upgraded freight track, on seven corridors. Calibrated to
   the Heartland Flyer's 80,000 riders a year (Amtrak FY2024). At four trains a day, I-20 (Dallas -
   Shreveport - Jackson, 0.60M new trips a year for $2.6B) and the Sunset route (Houston - New
   Orleans, 0.50M for $2.1B) lead. Monterrey (a gravity estimate past the border) gets 0.17M.
   Kansas City, Memphis and Albuquerque add little, because the data only has trips with a Texas
   end. All seven together are $14B of capital and run about $330M a year more than fares bring
   in. On the same routes, high-speed rail carries four to seventeen times the riders, at 25-75% of
   the riders per dollar of capital.
6. **Timing and the site** (`study/timing.py`, `study/timing.md`, `docs/`): one statewide plan
   under one budget. Dallas-Fort Worth runs DFW Transit's 2 million riders plan on its own
   timetable (`tools/build_dfw.py`); what it doesn't spend goes to the rest of the state. Every
   other project is valued the same way: travellers' gain from the same logit models, plus wider
   benefits (`texas/benefits.json`: congestion, crashes and emissions for each car-km off the road
   and air passenger-km out of the sky, and agglomeration), plus fares minus operating cost, over
   capital plus the operating deficit, across 50 years at 3%. Land tax near new urban stations (a
   Tax Increment Reinvestment Zone plus a Public Improvement District, borrowed against when a line
   opens) pays about 6% of the urban lines' capital. Projects go best ratio first and the budget
   is spent whether or not a ratio reaches 1 (the figures by 2100 are in `study/timing.md`, and the
   three scenarios side by side in `study/hsr_buildout.md`, "Where the plan stands"). A third
   scenario, **the whole map**, builds every high-speed corridor by 2100 with cheaper delivery and
   a ring-fenced Connectivity Program (`study/hsr_buildout.md`).
   The high-speed stations meet DFW's network on foot: Dallas beside Union Station, Fort Worth at
   Fort Worth Central. A second scenario, **metros first**, gives each metro its own budget stream
   and builds the metros decades sooner. The site (`docs/`, published with GitHub Pages; see "The site" below) has the
   story (`docs/index.html`), the plan by year (`docs/plan.html`), a **statewide map** with a trip
   planner (`docs/map.html`) and a DFW-style map for each big metro (`docs/metros/`). High-speed lines are drawn along Texas
   Central's corridor and NCTCOG's I-30 alignment where proposals exist, along the named highways
   elsewhere (`texas/hsr_alignments.json`; the model's track km are unchanged).
   Generated BRT follows streets lined with people and jobs, not highways (DFW Transit's street
   profile, `study/brt_streets.md`): 2% of BRT km on highways or their frontage roads, down from
   13%, and 2.57M people + jobs within 400 m of a BRT line, up from 2.33M.
7. **Toward DFW's transit share in the other metros** (`study/metro_potential.py`,
   `study/metro_potential.md`): a first look at how much of DFW's share each metro's layout
   allows, and what the generator, DFW's spending and DFW's policies get there. Build-out mode
   (DFW Transit's generator, `--buildout`) lets Austin and San Antonio grow networks their layout
   can carry: with DFW's policies, 5.2% and 4.2% of commutes on today's land use, against DFW's
   3.2% under the same treatment. The plan uses it for those two metros, at DFW's 75-year rate.
   Houston reaches 3.75% with its default network once the policies go on top of today's
   calibration (`study/houston_policies.md`: refitting the constant under them had cancelled them).
   Then, in `study/urban_metros.md`: each metro's own growth and the 2 million plan's station-area
   land use (2050, 2100); the policy package and DFW's 75-year budget in Houston, Austin, San
   Antonio and El Paso; lines chosen by the full demand model rather than the sketch; and branches
   off shared trunks. The shares they reach are under Results, above.

## What it would take to build every high-speed corridor

`study/hsr_buildout.md`: a cabinet session (five memos in `study/cabinet/`: finance, infrastructure costs, land use and demand, network design and the line router, and an audit of the model) on getting Brownsville, Laredo, Lubbock and Amarillo, El Paso and Oklahoma City built by 2100, and a phased plan of work for the people who would implement it. Its opening section, "Where the plan stands", is generated from the model (`python study/plan_record.py`, after `python study/timing.py`): the three schedules, the branches, what each lever is worth, the Auditor's review and the metros' networks. `python study/decade_review.py` applies the Auditor's gates decade by decade (`study/decade_review.md`; observed riders, once there are any, go in `data/observed/ridership.csv`), and `python study/router.py` measures how the generated metro networks read to a rider (`study/router.md`).

`study/second_session.md`: the cabinet back with the transit planners of Houston, DFW, San Antonio, Austin, El Paso, the Valley and the mid-size cities, reviewing the whole plan after the line planner. Everyone files a fight, a big swing and a number they don't believe; the governor answers all 26 items (adopt, test or reject) and sets the next plan of work.

## The site

`docs/` is the website, served by GitHub Pages (Settings, Pages: deploy from the `main` branch,
`/docs` folder), in DFW Transit's style (`study/site_parity.md`), tidied after a usability review by designers
and residents (`study/site_review.md`). Every page opens in 2050 and shares one bar of links:

- `index.html`: the story, its numbers read from the model's data
- `plan.html`: the plan by year (the dashboard: the three schedules, the levers, every metro)
- `map.html`: the statewide map, with a line panel, station pages and a **trip planner** between any two
  high-speed stations in any year and schedule, handing over to the metro maps
- `metros/<id>.html`: DFW Transit's own map page for each big metro (line and station pages, a door-to-door
  trip planner, data layers, a diagram), on the metro's own model

Rebuild after a model run, in this order: `python study/metro_values.py` (if a metro's lines, growth or costs changed),
`python study/timing.py`, `python study/decade_review.py`,
`python study/plan_record.py`, then `python tools/build_site.py`, `python tools/build_metro_maps.py`,
`python tools/build_state_map.py`, `python tools/build_metro_pages.py`, `python tools/build_trip_planner.py`
and `python tools/build_site.py` again (it links the metro pages). Names come from DFW Transit's
`metro/names.py` (hand fixes in `urban/names/<id>/`); each metro's editable tables (`stages.csv`,
`service.csv`) and validation report from `python tools/metro_tables.py`.

## Reusing DFW Transit's code

For now `dfw-transit` is a git submodule at `vendor/dfw-transit`
(`git submodule update --init`); scripts put it on the Python path. The urban layer runs DFW
Transit's `metro` package with `METRO_HOME=urban`, so the registry (`urban/metros.json`), inputs
(`urban/data/metros/<id>/`) and networks (`urban/generated/<id>/`) live here:

```
python tools/build_metro_registry.py
python tools/fetch_transit_use.py
(cd vendor/dfw-transit && for id in houston austin ...; do METRO_HOME=../../urban python -m metro fetch $id; done)
python study/urban_metros.py calibrate && python study/urban_metros.py generate && python study/urban_metros.py summary
``` Packaging it
(`pip install git+https://github.com/dgoodenough/dfw-transit`) would replace the submodule.
