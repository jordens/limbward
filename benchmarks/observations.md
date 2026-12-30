# Reproducing the graze benchmarks

A recording gives a clock time for each disappearance (D) or reappearance (R). A prediction gives a second sequence at the same telescope. The two sequences can differ in length, so pairing contacts by row number can turn one missed flash into a string of spurious timing errors. The [benchmark results](README.md) combine comparisons that require a match with two that use the recording directly.

## Replay a fixed-site comparison

[Prepare the Paint Rock report](../docs/data-acquisition.md#prepare-a-calculation) in a checkout environment. Run the [two-instrument comparison](replay.py) and plot the lunar outline at the recorded times.

```sh
python benchmarks/replay.py PaintRock
python -m limbward.planner build/paint-rock.json build/paint-rock.svg --comparison
```

At each recorded UTC, **clearance** is the radial distance of the stellar ray from the Moon’s centre minus the distance of the skyline in that direction. A positive value puts the ray outside the predicted outline. A contact would have zero clearance in a perfect geometric fit. Even an unmatched contact therefore tells us something about the model.

The comparison plot can place both observations on one station’s scan when that scan covers every plotted lunar angle. A point then appears at the reference station’s time for reaching that angle. Its clearance still comes from its own telescope at the recorded UTC. Without full coverage the plot uses each station’s own ray and clock. If the record gives a symmetric UTC tolerance (`time_accuracy_s`), the bars span the clearances sampled within that tolerance.

A **timing residual** is observed UTC minus calculated UTC for an identified pair. When you [reduce a recording](../docs/data-acquisition.md#compare-a-recording), Limbward matches D to D and R to R in time order at each station. Among alignments within `--gate` seconds per pair, it maximizes the pair count, then minimizes the sum of absolute timing residuals. The mean absolute error covers only those pairs. [Needleman & Wunsch (1970), dynamic programming for sequence alignment](https://www.sciencedirect.com/science/article/pii/0022283670900574)

## How much does the catalogue epoch matter?

To judge an issued forecast, compare the recording with the times sent to observers. To reconstruct the geometry, use measured Earth orientation for the observing date and propagate the stellar solution to that date. These two inputs age differently.

Earth orientation is tabulated by date. Across these sites the final daily UT1 errors correspond to at most 11 mm of eastward position uncertainty and each polar motion error to at most 2.3 mm of site displacement. The stellar position comes from a fit over a limited observing period. At a lunar distance of 384,400 km, a proper motion error of 0.1 milliarcsecond per year accumulates to **1.86 m in ten years** before projection.

We [propagate the catalogue covariance](../docs/graze_geometry.md#uncertainty-on-the-stellar-cut) and compare ray heights at the same angle around the Moon. The table gives the largest sampled formal standard deviation across each campaign. A shift along the track can also change the UTC of a contact.

| Recording | Years from catalogue epoch | Ray height σ |
|---|---:|---:|
| Japan 2014 | −1.89 | 0.39 m |
| South Leigh 2017 | +1.10 | 0.17 m |
| Japan 2018 | +2.03 | 0.61 m |
| Tunstall 2019 | +3.23 | 2.27 m |
| South Leigh 2020 | +4.16 | 0.22 m |
| Shiga 2023 | +7.61 | 0.24 m |
| Hannut 2024 | +8.82 | 0.29 m |
| Paint Rock 2024 | +33.66 | 21.1 m |

Even the smallest entry exceeds the 0.10 m modelling allowance. The shift is shared across nearby telescopes, so adding stations cannot average it away. Holding the star fixed lets us isolate the effect of changing terrain in a replay. Assigning the remaining discrepancies to terrain alone would require independent stellar positions.

The [Gaia DR3 source records](https://gea.esac.esa.int/archive/documentation/GDR3/Gaia_archive/chap_datamodel/sec_dm_main_source_catalogue/ssec_dm_gaia_source.html) also give reasons to question uniform motion. Gaia flags the 2020 South Leigh source as non-single. The renormalised unit weight error, a fit statistic expected near one, reaches 5.88 at Tunstall and 2.62 for Japan 2018. Formal errors cannot describe an unmodelled orbit or tell us which component disappeared. [Spica](#spica) uses Hipparcos instead.

To repeat the calculation without lunar terrain, prepare the [reference data and geoid](#repeat-the-grid-comparison) and the [observations archive](#two-further-tests-of-state-and-sequence), then run `python benchmarks/stellar.py --data data`. The event files and [array stars](array-stars.json) supply the catalogue errors and correlations.

## Japanese arrays

For the 2014 and 2018 arrays we start from the reported observations in Herald & Gault’s Lunar Occultation Archive. The archive also includes a reduction using lunar altimetry. Using the original UTCs and station coordinates lets us test our own prediction independently of that reduction. [Archive VI/132C](https://cdsarc.cds.unistra.fr/viz-bin/cat/VI/132C) · [Extract](japan-grazes.csv) · [Catalogue field definitions](https://vizier.cfa.harvard.edu/ftp/cats/VI/132C/ReadMe)

### Which parts of a recording can be scored?

At each telescope we extend the first-to-last D/R span by one second at both ends, clipped to known recording boundaries. This defines the prediction window. Only part of that window has a known observed state.

We select GPS-timed video frame measurements with reported accuracy greater than zero and at most 50 ms. In archive fields this requires `Meth1=G`, `Time=G`, `Cert=1` and blank `DupErr` and `Valid`. We measure clearance at every qualifying D or R. Some rows identify a particular component of a multiple star, including 12 in 2014 and ten in 2018. These enter the clearance summary but cannot establish a match to a single model ray.

Removing such rows and joining the remaining ones could invent a flash. Instead, every component label, rejected timing, blink, recording boundary or unknown phenomenon breaks the sequence. Within each uninterrupted run, only adjacent opposite contacts establish a known state. D followed by R bounds darkness and R followed by D bounds a flash.

### What changes when the terrain changes?

We use each instrument’s WGS84 position, converting mean-sea-level height to ellipsoidal height with EGM96. Stellar positions come from Gaia DR3, propagated from epoch J2016.0. The two runs for a given star change only the terrain. [2014 observations](https://vizier.cfa.harvard.edu/viz-bin/VizieR?-source=VI/132C/lunarocc&CatID=R&CatNum=1072&Graze=G) · [2014 star](https://vizier.cfa.harvard.edu/viz-bin/asu-tsv?-source=I/355/gaiadr3&Source=3361342187261105152) · [2018 observations](https://vizier.cfa.harvard.edu/viz-bin/VizieR?-source=VI/132C/lunarocc&CatID=R&CatNum=2223&Graze=G) · [2018 star](https://vizier.cfa.harvard.edu/viz-bin/asu-tsv?-source=I/355/gaiadr3&Source=6265374394490973184) · [Published 2014 terrain comparison, fig. 4](https://www.kwasan.kyoto-u.ac.jp/hosizora/astron/astron26/astron26.pdf#page=35)

**State disagreement** is the sum of observed darkness predicted bright and observed brightness predicted dark. Both the scored duration and the disagreement sum over telescopes, so simultaneous recordings contribute separately. No pairing is needed. A second calculation shortens each interval at both ends by the respective reported timing accuracies and scores any interior that remains.

**Flash recovery** requires the two observed ends of a flash to match consecutive predicted contacts under the ordered rule above with a 1 s gate. An unmatched observation is a missed contact under that rule. A surplus prediction has no eligible match, which can also happen in a gap in the recording. Only intervals of known state can establish how much time the model gets wrong.

| Array | Known state | Disagreement, global → 60 m | Contacts paired, global → 60 m | Flashes recovered, global → 60 m |
|---|---:|---:|---:|---:|
| ZC 1072, 2014 north | 969.42 s | 192.25 → 14.14 s | 28 → 130 of 136 | 1 → 51 of 57 |
| ZC 2223, 2018 south | 1,662.36 s | 120.67 → 4.96 s | 38 → 112 of 118 | 6 → 42 of 47 |

Why keep both measures? For an isolated flash of width *w* shifted by *d*, the non-overlapping portions total twice the smaller of |*d*| and *w*, provided both flashes lie inside the window. Omitting the flash altogether costs just *w*. A prediction can thus score better on duration by missing a flash than by getting its time wrong.

### Repeat the grid comparison

Fetch the reference data and global raster. The first [replay](japan.py) obtains the fine terrain if needed. The second selects the global raster. Replace `1072` with `2223` for the southern array. Supply `--geoid PATH` if the EGM96 grid is outside `/usr/share/proj/egm96_15.gtx`. The output identifies the raster and geoid by hash.

```sh
python -m limbward.fetch --data data
python benchmarks/japan.py 1072 --data data --audit
python benchmarks/japan.py 1072 --data data --audit --terrain ldem_16.lbl
```

The solver reports [unresolved time](../docs/graze_geometry.md#what-does-a-ten-centimetre-budget-cover) over the full prediction windows. Both fine-grid runs returned zero. This checks the search for crossings independently of how well they match the recordings.

The [association audit](sequence.py) tests how strongly the result depends on the matching rule. In the edit distance of Victor & Purpura, shifting a contact by a chosen time costs as much as deleting it and inserting another. At a break-even time of one second this alternative gives the same contact and flash counts as ordered matching on both grids for both campaigns. Raising the time from 0.5 to 2 s increases the 2014 global-grid flash count from 0 to 9 and the fine-grid count from 49 to 51. The exact counts depend on the rule, but the advantage of the fine terrain persists. [Victor & Purpura (1996), temporal edit distance](https://doi.org/10.1152/jn.1996.76.2.1310)

## Two further tests of state and sequence

For these campaigns place the [official observations update](https://occultations.org/sw/occult/Latest_Observations.zip) in `data/Latest_Observations.zip`. The reader verifies the snapshot hash. Run the two commands above with the target number from each heading. Both campaigns report 0.04 s timing accuracy for the eligible contacts.

### SAO 77604, Shiga, 11 August 2023

The three telescopes in graze 2023/13 test whether good agreement in duration implies a correct sequence. We used Gaia DR3 3443011677589259136, the only DR3 source within 5 arcseconds of the XZ80Q position. Sôma independently identifies the same star. His diagram includes a height adjustment, so we compare directly to the recorded times. [Gaia source](https://vizier.cfa.harvard.edu/viz-bin/VizieR?-source=I/355/gaiadr3&Source=3443011677589259136) · [Sôma's reduction](https://mitsurusoma.higoyomi.com/files/sm230811al.png)

On the 60 m grid, 27 of 41 eligible contacts paired with a mean absolute error of 0.056 s. Only four of 14 flashes had both ends reproduced. Almost all the disagreement was **missed darkness** (1.956 s of 1.960 s). The calculation stayed bright through nearly all of the ten remaining flashes, merging them across brief recorded disappearances.

Could timing tolerances explain the missing darkness? After trimming the endpoints, 1.44 s of missed darkness remained in 198.70 s. Three dark interiors stayed bright throughout in the model. Halving the maximum step from 50 to 25 ms with `--station-step 0.025` preserved all pair and flash counts and changed total disagreement by less than 1 ms. Neither check removes the discrepancy.

### XZ 13749, Hannut, 25 October 2024

The converse occurs at the two stations of graze 2024/8. We used Gaia DR3 684705168093860608, which matches SAO 80604 in position and proper motion. With 60 m terrain the replay recovered all 15 flashes and paired 30 of 30 contacts at one telescope and four of six at the other. The paired mean absolute error was 0.079 s.

Yet the prediction contained 44 contacts in the two windows. Across 221.630 s of known state it missed 9.087 s of darkness, of which 8.040 s survived trimming. Recovering every flash still left substantial errors in the duration of occultation.

## South Leigh

Here a published forecast supplies a second prediction. The replay pairs Limbward contacts within one second. For GRAZPREP we use the [forecast correspondences](south-leigh-2017.csv) and [2020 timings](south-leigh-2020.csv) in place of a one-second gate. A gate would discard precisely the large forecast errors we want to measure.

Prepare both terrain grids before running the offline check of the Limbward sequences at the reported stations.

```sh
python -m limbward.fetch --event benchmarks/south-leigh-2017.json
python -m limbward.fetch --event benchmarks/south-leigh-2020.json
python benchmarks/replay.py SouthLeigh
```

**81 Tauri, 2017.** The observer identified the forecast contacts corresponding to the video times (reported accuracy 0.040 s). The third measured contact appears out of order in the presentation. Four of the 13 timed contacts fall between the two excerpts in the [archived light curves](https://vizier.cds.unistra.fr/viz-bin/VizieR?-source=B/occ/moon&SAO=93978), so the excerpts alone cannot reconstruct the sequence. Three forecast-only bright-limb rows lack sufficient visibility for scoring. We sum state disagreement from 19:16:00 UTC through the final timed disappearance at 19:18:19.569. The forecast position was about 7 m from the telescope. [IOTA reduction](https://www.stargazer.me.uk/grazes/2017-02-05_GRAZE_81Tau%20SouthLeigh/Reduction-text.JPG) · [Forecast and comparison, slides 10 and 19](https://esop36.de/lections/ESOP36-Graze_Occultation_of_81Tau.pdf#page=19)

**SAO 109952, 2020.** The screenshot shows ten forecast contacts and the archive gives eight video UTCs (reported accuracy 0.010 s). The forecast and telescope positions differ by 16 m. The comparison therefore includes the effect of using the actual telescope position in the replay. [Forecast screenshot](https://www.stargazer.me.uk/grazes/2020-02-27_GRAZE_S109952_SouthLeigh/780m%20South_GRAZPREP.JPG) · [Archived station and UTCs](https://vizier.cfa.harvard.edu/viz-bin/VizieR?-source=VI/132C/lunarocc&CatNum=109952&Graze=G)

## Spica

At Paint Rock the replay recovered both sequences, yet the timing errors differed between telescopes. With local refinement of a 50 ms scan, the ten Dunham1 video contacts gave a mean absolute timing error of 0.047 s and a mean absolute clearance of 7.7 m. The eight Dunham2 contacts gave 0.146 s and 23.3 m. Both timing and clearance show the larger discrepancy at the second telescope. [Station records](paint-rock-2024.json) · [GRAZPREP KML](https://occultations.org/publications/rasc/2024/RiedelGEfiles4.zip)

The [Hipparcos-2 catalogue](https://vizier.cfa.harvard.edu/ftp/cats/I/311/ReadMe) fitted seven parameters to HIP 65474, including two accelerations. We use its position and proper motion for a linear extrapolation. The short fit gives no reason to assume constant acceleration for three decades. The 21 m scale describes the formal uncertainty of the linear extrapolation only. The agreement between predicted and recorded sequences cannot identify the occulted component.

To reproduce the correlations, assemble the upper triangular matrix $U$ column by column from the main and [seven-parameter records](https://vizier.cfa.harvard.edu/ftp/cats/I/311/hip7p.dat). Following [Michalik et al. (2014), p. 15](https://arxiv.org/pdf/1407.4025#page=15), use $\nu=92-7$ and $s_0=(1-2/(9\nu)+27.38\sqrt{2/(9\nu)})^{3/2}$. Multiply each diagonal entry by $s_0/\sigma_i$ using the tabulated errors. Invert $U^\mathsf{T}U$ **before** extracting the first five parameters. Combine their marginal correlations with the published standard errors.

A published limit tests a different quantity. Run `python benchmarks/spica.py` for the path comparison. Across 73 sea-level entries in Occult’s southern path, Limbward’s closest approach ranged from 0.041 s earlier to 1.025 s later than Occult’s whole-second times. At one sample on each limit the solar cusp angles agreed within 0.012°. Component identity matters here because Occult places component Ab’s path about 100 m south and 0.2 s earlier than Aa’s. Limbward models one point source per project. [Event](spica-2024.json) · [Path rows](spica-occult-path.csv) · [Occult southern path](https://occultations.org/publications/rasc/2024/20241127SpicaSlimit.txt) · [Northern path](https://occultations.org/publications/rasc/2024/20241127SpicaNlimit.txt) · [GRAZPREP KML](https://occultations.org/publications/rasc/2024/RiedelGEfiles1.zip)
