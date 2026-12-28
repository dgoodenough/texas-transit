# Review of the Texas plan, December 2026

What was read: the intercity model, high-speed corridors, finance and timing code, the metro networks,
and all three statewide pages plus the metro maps (desktop and phone). The findings below describe the plan as it was then;
the next section says what was changed since.

**In short:** Dallas-Houston, Houston-San Antonio and I-35 are still the best intercity lines, but they return less than published. Four
optimistic choices add up: together they take the high-speed programme from 0.58 back per dollar to 0.35.

## What was done about it

| | Before | After |
|---|---|---|
| High-speed programme, back per dollar | $0.57 | **$0.33** |
| Dallas-Houston | 1.06 | **0.68** |
| Intercity trips a year, 2100 | 106M | **71M** |
| Metro lines outside DFW | 80 lines, $159B | **73 lines, $110B** |
| New daily metro trips, 2100, DFW included | 4.9M | **4.0M** |
| Projects that return what they cost | 17 of 103 | **9 of 96** |

"Before" is the published plan. DFW's own part changed too (its review is in the DFW Transit repository).

1. **High-speed returns:** all four changes are in: only trips of 50 miles or more count, growth adds up to the Census projection, trains are
   added where seats run out, and building carries interest. No high-speed line now returns what it costs. Dallas-Houston, Houston-San Antonio
   and both halves of I-35 return 0.63 to 0.68; the rest 0.33 or less.
2. **Shared track:** each metro line is charged only for track that isn't built yet (`study/metro_values.py`), and credited only with the riders it adds.
3. **Unconnected first lines:** in the four big metros, one line still opens well before it meets another: El Paso's Mesa BRT, 2027, alone until 2045 (was
   2063). Three outer lines never meet one: Houston's Cypress Line and Pasadena-Seabrook BRT, San Antonio's Schertz-New Braunfels BRT.
4. **Duplicates:** seven weak lines are out, four of them in San Antonio (`urban/drop_lines.json`), including Nacogdoches BRT. The rest were revalued, not redrawn.
5. **Feeder buses:** charged by the hours they run, as in DFW.
6. **Build order:** the search used to open the Gulf Coast line second, partly because other states pay for some of it. It now leaves out what they pay, and
   projects returning at least half their cost go first. The Triangle opens 2033 to 2047; the Gulf Coast in 2092.
   Against plain best ratio first the search is worth 12% more, and still ahead with costs up 45% and riders down 30% (re-run on this plan; the other tests in
   `study/session3_tests.md` were not re-run and quote the earlier one).

Of the pages: headline trip times and the numbers in the notes now come from the data, both pages give the same cost for a metro, trips on the statewide map
stay in the link, lines are named for the places they serve, controls are larger, DFW's 2M target is off the other metros' charts, and a test checks that the
README quotes the last run.

**Not done:** the metro networks were drawn on the old, faster growth and have not been redrawn.

## What to fix, most important first

### 1. High-speed rail's returns are too high

Each choice was changed on its own, then all together. The re-run values every line in the original fixed order,
so single lines differ from the published table (Dallas-Houston is 1.31 here, 1.06 there). Compare the change, not the level.

| Change | All 16 lines | Dallas-Houston | I-35 south | Trips, 2050 |
|---|---|---|---|---|
| As it is | 0.58 | 1.31 | 1.09 | 72.6M |
| Count only trips of 50 miles or more | 0.53 | 1.24 | 0.96 | 64.3M |
| Growth that adds up to the Census projection | 0.45 | 1.03 | 0.86 | 65.5M |
| Enough trains for the riders | 0.55 | 1.28 | 1.16 | 72.6M |
| All of these, plus interest while building | **0.35** | **0.86** | **0.68** | **57.7M** |

- **Short trips counted as intercity.** The model treats 95% of car trips between zones as long. In the survey 62% are
  50 miles or more. Austin-San Antonio is 55%, Dallas-Sherman 41%, College Station-rural east 17%.
- **Growth is the largest effect.** The county trends add up to 496M Americans in 2100; the Census Bureau projects 366M.
  They give Texas 47.8M people in 2060; the Texas Demographic Center's middle projection is 42.6M. Austin reaches 8.7M by 2100.
  The metro lines use the same growth, so their returns are too high as well. That was not re-run.
- **Trains are too few for the riders.** With everything built, 2050 riders are 178% of the seats on Dallas-Denton and about 130% on
  Dallas-Houston. By 2100, 29 of 38 links are over 70% full. Running enough trains costs $4.5B a year in 2050, not $3.5B.
- **No interest is charged** during the eight years of building.

### 2. Metro lines that share track are each charged for it

The statewide plan has $159B of metro lines. The metros' own studies cost the same networks at $138B. Metros
with one line match exactly; those with overlapping lines don't (Houston $75.1B against $65.4B). About **$21B is counted twice**,
which makes those lines look worse and open later.

### 3. The first metro lines often connect to nothing

| Line | Opens | Meets another line |
|---|---|---|
| El Paso: Mesa BRT | 2027 | 2063 |
| Austin: I-35-San Jacinto BRT | 2027 | 2045 |
| Houston: Colonial-Highway Boulevard BRT | 2057 | 2079 |
| El Paso: Rojas BRT | 2035 | 2047 |
| Houston: Lexington-Airport BRT | 2044 | 2050 |
| Houston: Cypress Line, Fairmont-Bay Area BRT; San Antonio: I-35 BRT | 2066-2079 | never |

"Meets" means stations within 400 m, best-ratio schedule. Their riders are a share of the finished
network's riders, so a line on its own is probably overvalued. The order should value each line on what is open that year.

### 4. Some lines duplicate each other

Share of line length within 300 m of another line: San Antonio 56%, El Paso 52%, Austin 47%, Houston 35% (DFW 33%).
Sharing a trunk downtown is normal. These look like one line drawn twice:

- **San Antonio:** all of Nacogdoches BRT runs along Fredericksburg-O'Connor BRT; 58% of Blanco Road-Broadway along Blanco Road-US-281;
  73% of the Red Line along Wurzbach-Loop 410 BRT.
- **Houston:** 57% of Lexington-Airport BRT along Southwest Freeway-Lexington BRT.
- **Austin:** 87% of the Round Rock Line along the Leander Line (one railway, two services).

### 5. The metro lines' feeder buses are undercosted

Same issue as in DFW, explained in the DFW review. It affects the four policy metros: Houston, San Antonio, Austin and El Paso.

## The pages

1. **"Houston to Austin in an hour and a half" is not true until 2094.** That is when the direct line opens. From 2041 the trip is
   2 h 14 min with a change in San Antonio, about $99.
2. **The same metro shows different costs.** Houston's lines open by 2050 cost $13.4B on the plan page and $10.9B on Houston's map. The map lets
   costs fall 25% by 2055; the statewide plan does not. Shared track (item 2) adds to it.
3. **The study says the plan overspends and the page says it has money left.** `study/timing.md` prints "-$22.3B unspent"; the plan page
   says $45.0B to spare. The page is right: the study's line leaves out what neighbouring states pay.
4. **Trips can't be shared.** On the statewide map a trip, year and schedule are lost on reload. The North America map keeps them in the link.
5. **DFW's story says no high-speed line is planned between Dallas and Fort Worth;** this plan opens one in 2067. One needs a note.
6. **Line names are hard to say aloud:** "Colonial-Highway Boulevard BRT", "Barryknoll-Fertitta Center BRT". Name them for the places at each end.
7. **Small controls:** 82 on Houston's map are under 24 pixels, which is hard to tap.

## The README is out of date

| README | Current study |
|---|---|
| Texas Central about 4.9M trips a year | 11.6M (2050) |
| 14 corridors | 16 |
| First four lines: 41M trips for $68B | 32.7M for $109B |
| Transit share in 2100: Houston 7.7%, San Antonio 9.0%, Austin 10.3%, El Paso 6.5% | 6.6%, 8.7%, 10.6%, 8.6% |

The 4.9M is labelled as an early look at today's travel, but a reader will take it as the answer. A test that the README quotes the results, as in the
North America repository, would stop this.

## What holds up

- The Red Line warning is honest and right: the model gives 16,000 riders a day; the National Transit Database counts about 1,600.
- Most of the lowest-return corridors are already labelled as a choice to connect the state, not as paying their way.
- Trip planning, schedules, dark mode and the phone layout work.

## Not checked

Street-level alignments, whether each station site is buildable, and map backgrounds (blocked here). Lines were not re-planned: the build order under these
corrections could differ.
