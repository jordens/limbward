# How closely do station predictions reproduce recorded grazes?

Two telescopes just **49 m apart** recorded different grazes of Spica in 2024. At one telescope the star reappeared for 0.348 s while at the other it remained hidden. Replaying the event at the two reported positions, Limbward put the flash at the correct telescope and predicted it would last 0.416 s. It recovered all 18 recorded disappearances and reappearances. [Dunham et al., observing sites and light curves](https://occultations.org/publications/rasc/2025/20241127Spica.htm) · [Video reductions](https://occultations.org/publications/rasc/2025/Reducing_A_Graze_With_Pymovie_and_Pyote.pdf#page=3)

A [regional search](#regional-graze-search) can bring both observers to the right neighbourhood. To choose between those sites we need to predict which gaps between lunar ridges the star will cross. We replayed recorded grazes at the reported sites without fitting time or position offsets. The recordings test the predictions in three ways.

## Does the star reappear between ridges?

We replayed two Japanese campaigns, changing only the lunar elevation grid. We counted a flash as recovered when the predicted reappearance and subsequent disappearance were consecutive and each fell within one second of its recorded time.

| Flashes recovered | Global grid | 60 m grid |
|---|---:|---:|
| Northern limb, 2014 | 1 of 57 | **51 of 57** |
| Southern limb, 2018 | 6 of 47 | **39 of 47** |

A second check avoids having to decide which contacts correspond. At a recorded contact the ray to the star should pass close to the predicted lunar outline. Across all qualifying contact times, including unmatched ones, the median absolute distance to that outline fell from 66 to 5 m in 2014 and from 74 to 3 m in 2018. Both measures favour using fine terrain to place a telescope. [Scoring rules, recordings and replay](observations.md#japanese-arrays)

## How long is the star hidden?

The sequence alone tells us little about the duration of a discrepancy. We summed the time for which the model and recording disagree on whether the star is visible, counting each telescope separately. Two campaigns show why this measure and the flash count belong together.

* At [Shiga](observations.md#sao-77604-shiga-11-august-2023), the 60 m calculation recovered just **4 of 14 flashes**, yet disagreed with the recording for only **2.00 s in 200.26 s**. It missed short disappearances, merging successive flashes into a single bright interval.
* At [Hannut](observations.md#xz-13749-hannut-25-october-2024), the same method recovered **all 15 flashes**. It also predicted 44 contacts against 36 eligible observations and missed **9.20 s of darkness in 221.63 s**.

## How close are the contact times?

For two South Leigh recordings we can compare the historical GRAZPREP forecast with a Limbward replay using 60 m terrain and standard air. To give both predictions the same timing test, the table averages absolute errors only over contacts identified in both. The sequence differences matter because a missing flash contributes **nothing** to that average.

| Recording | GRAZPREP | Limbward | Shared contacts |
|---|---:|---:|---:|
| [81 Tauri, 2017](observations.md#south-leigh) | 3.474 s | 0.041 s | 11 of 13 |
| [SAO 109952, 2020](observations.md#south-leigh) | 1.949 s | 0.056 s | 8 of 8 |

Limbward recovered both recorded sequences. GRAZPREP 4.03 missed a 5 s flash in 2017 and the 2020 forecast added a 2 s flash. The [Tunstall recording](tunstall.md) allows a different comparison. Its whole-second timings resolve a 10 s shortfall in the duration predicted by Occult, but barely resolve the roughly 1 s shortfall in the Limbward replay.

Can we attribute the South Leigh differences to terrain? In the [2017 scoring window](observations.md#south-leigh), the archived forecast disagreed with the recording for 30.373 s. In Limbward, switching from the global to the fine grid reduced disagreement from 11.622 s to 0.490 s. Keeping the fine grid and changing the stellar catalogue from Gaia to Hipparcos raised it to 2.192 s. Both inputs matter. The exact stellar solution used for the forecast is unknown, so these trials cannot isolate the cause of the gap between programs.

The recordings support using the fine grid for station planning and checking short features individually. Contacts in a single graze share a stellar position and much of the same terrain. Even dozens of close matches in one graze cannot establish a timing allowance for the next one.

[Replay a fixed-site comparison](observations.md#replay-a-fixed-site-comparison) · [Atmosphere, sampling and exposure](tunstall.md#what-changes-the-prediction) · [Spica path and component checks](observations.md#spica)

## Regional graze search

The calendar has a separate test. Can it recover published graze limits closely enough to find events in a region? We matched the 2026 North American survey to the published stellar limits by catalogue identifier and northern or southern limb. For each published position we measured the distance to the nearest point on a calendar track segment near the published UTC. [IOTA/RASC reference and path data](https://occultations.org/publications/rasc/2026/nam26grz.htm)

The magnitude-6.5 search recovered **all 146 eligible limits**. All 3,487 positions between 170° W and 50° W, 15° N and 75° N passed the 20 km criterion. The median distance was 0.77 km and the largest was 6.47 km. Even the median exceeds the separation of the two telescopes that recorded different sequences for Spica. Use the calendar to select a graze, then calculate the local sequence at the proposed site.

The published list uses its own observing cuts and eclipse exceptions, so the test measures recovery of that selection. To repeat it, run

```sh
limbward search --year 2026 --bbox=-170,15,-50,75 --output north-america.html
python benchmarks/survey.py north-america.html
```
