# What can whole-second timings resolve?

James Appleton recorded the star ZC 2401 disappearing twice behind the Moon at Tunstall Forest on 26 March 2019. The published timings let us compare the length of the second occultation with two predictions. They leave a much harder question about a possible brief dip near the first reappearance. [OASI forecast and recordings, table 2](https://oasi.org.uk/archive/observations/grazing_occs/grazing_occs.php) · [Timing diagram](https://oasi.org.uk/archive/observations/grazing_occs/20190326_ZC2401_timings.png)

## How long was the star hidden?

The second disappearance and return bound a recorded dark interval of 94 s. The table gives each observed time minus the corresponding prediction. A negative residual means the contact occurred earlier than predicted.

| Later contact | Observed UTC | Observed minus Occult | Observed minus Limbward |
|---|---|---:|---:|
| Disappearance | 03:30:14 | −6 s | −0.59 s |
| Reappearance | 03:31:48 | +4 s | +0.49 s |

The duration residual is the residual at reappearance minus the residual at disappearance. Occult predicted the disappearance late and the return early, shortening the interval by 10 s. The replay with Limbward and Gaia Data Release 3 (DR3) shortened it by about 1 s.

The published video times are rounded to the nearest second. Opposite rounding errors at the two ends can change the measured duration by as much as 1 s. **The observation clearly resolves the discrepancy in the published Occult forecast. The Limbward discrepancy is comparable to the rounding limit.**

## What changes the prediction?

Near the first reappearance, the standard atmosphere shifts the ray about 22 m inward relative to vacuum. We used the same 60 m lunar grid in both calculations and fixed the telescope height at 55 m above the ellipsoid, using the reported 10 m above mean sea level and local EGM96 geoid undulation of 44.884 m. [Field report, p. 18](https://oasi.org.uk/NL/NL_201906.pdf#page=18) · [Event and stellar solution](tunstall-2019.json)

With standard air the ray clears the ridge for 0.448 s and then dips behind it for 0.044 s. At maximum clearance the ray passes 7.7 m above the outline. In the dip it penetrates only 0.51 m. The [formal stellar uncertainty](observations.md#how-much-does-the-catalogue-epoch-matter) alone is about 2.3 m in ray height. The predicted dip is therefore too shallow to establish that the star passed behind this ridge.

Even for the nominal track, both distances are smaller than the 10.3 m Fresnel length at 550 nm. Appleton saw no flash on frame review. To decide whether the geometric sequence should be visible would require predicting the [diffracted light](../docs/graze_geometry.md#illumination-and-the-recorded-signal) integrated over each 20 ms exposure.

## Reproduce the comparison

From the checkout, run the [fixed-site comparison](replay.py) for 03:28:55–03:32:00 UTC. It checks the vacuum and standard-air DR3 sequences with local refinement of a 50 ms scan.

```sh
python -m limbward.fetch --event benchmarks/tunstall-2019.json
python benchmarks/replay.py Tunstall
```
