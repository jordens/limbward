# How closely do station predictions reproduce recorded grazes?

Two telescopes just **49 m apart** recorded different grazes of Spica in 2024. At one telescope the star reappeared for 0.348 s while at the other it remained hidden. A retrospective Limbward calculation gave a 0.398 s flash at the first telescope and continuous darkness at the second. Across the two full recordings the mean absolute timing errors were 0.047 s and 0.146 s respectively. [Dunham et al., observing sites and light curves](https://occultations.org/publications/rasc/2025/20241127Spica.htm) · [Video reductions](https://occultations.org/publications/rasc/2025/Reducing_A_Graze_With_Pymovie_and_Pyote.pdf#page=3)

A [regional search](#regional-graze-search) can bring both observers to the right neighbourhood. To choose between those sites we need to predict which gaps between lunar ridges the star will cross. We replayed recorded grazes at the reported sites without fitting time or position offsets. Both telescopes share the same [uncertain stellar position](observations.md#how-much-does-the-catalogue-epoch-matter). The strongest test of the terrain model is to hold that position fixed and change only the grid.

## How much does fine terrain improve the prediction?

We replayed two Japanese campaigns, changing only the lunar elevation grid. At each telescope we measured how long prediction and recording disagreed about whether the star was visible. We also measured how far the ray lay from the predicted skyline at every qualifying recorded contact. Both tests include observations without a matching prediction.

| Campaign | Time in disagreement, global → 60 m | Median absolute clearance, global → 60 m |
|---|---:|---:|
| Northern limb, 2014 | 192.25 → 14.14 s | 66 → 5 m |
| Southern limb, 2018 | 120.67 → 4.96 s | 72 → 2 m |

Fine terrain reduced the duration of disagreement by more than a factor of ten in both campaigns. The remaining distance errors include the stellar position, station coordinates and observation timing. They cannot be attributed to the terrain alone. [Scoring rules, recordings and replay](observations.md#japanese-arrays)

## How long is the star hidden?

A flash has two endpoints. Even when both can be paired with the recording, small timing shifts can add up across an array. Conversely a sequence may look quite different because the star briefly disappeared several times.

* At [Shiga](observations.md#sao-77604-shiga-11-august-2023), the 60 m calculation disagreed with the recording for **1.96 s in 200.26 s**. It missed short disappearances, merging successive flashes into a single bright interval. Only four of 14 flashes had both ends reproduced.
* At [Hannut](observations.md#xz-13749-hannut-25-october-2024), the same method missed **9.09 s of darkness in 221.63 s** even though it recovered all 15 flashes.

## How close are the contact times?

For two South Leigh recordings we can compare the historical GRAZPREP forecast with a Limbward replay using 60 m terrain and standard air. To give both predictions the same timing test, the table averages absolute errors only over contacts identified in both. The sequence differences matter because a missing flash contributes **nothing** to that average.

| Recording | GRAZPREP | Limbward | Shared contacts |
|---|---:|---:|---:|
| [81 Tauri, 2017](observations.md#south-leigh) | 3.474 s | 0.040 s | 11 of 13 |
| [SAO 109952, 2020](observations.md#south-leigh) | 1.949 s | 0.056 s | 8 of 8 |

Limbward recovered both recorded sequences. GRAZPREP 4.03 missed a 5 s flash in 2017 and the 2020 forecast added a 2 s flash. The [Tunstall recording](tunstall.md) allows a different comparison. Its whole-second timings resolve a 10 s shortfall in the duration predicted by Occult, but barely resolve the roughly 1 s shortfall in the Limbward replay.

Can we attribute the South Leigh differences to terrain? In the [2017 scoring window](observations.md#south-leigh), the archived forecast disagreed with the recording for 30.373 s. In Limbward, switching from the global to the fine grid reduced disagreement from 11.661 s to 0.486 s. The grid explains a substantial difference within one program. The stellar solution used for the forecast is unknown, so the comparison between programs cannot isolate the cause.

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
