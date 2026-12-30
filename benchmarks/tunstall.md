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

At the first reappearance, even the number of predicted contacts depends on the physical inputs. We fixed the telescope height at 55 m above the reference ellipsoid, using the reported 10 m above mean sea level and the local EGM96 geoid undulation of 44.884 m. Both calculations used the same 60 m lunar terrain grid. [Field report, p. 18](https://oasi.org.uk/NL/NL_201906.pdf#page=18) · [Event and stellar solution](tunstall-2019.json)

In vacuum the DR3 calculation gives two dark intervals. With standard air the stellar ray moves 22 m inward near the first reappearance, just enough to pass behind a ridge again. This adds a third dark interval. Refining the time step from 50 ms to 1 ms and the skyline tolerance from 0.25 m to 0.001 m preserves the dip but changes its duration from 0.027 s to 0.043 s. At the original 50 ms step, changing only the stellar position and motion to the [Gaia DR4 solution](https://gea.esac.esa.int/tap-server/tap/sync?REQUEST=doQuery&LANG=ADQL&FORMAT=csv&QUERY=SELECT%20source_id,ref_epoch,ra,dec,parallax,pmra,pmdec,radial_velocity%20FROM%20gaiadr4.gaia_source%20WHERE%20source_id%3D4130337492996407808) restores the two recorded intervals. All four calculated times then round to the published UTCs.

Could the video distinguish these alternatives? In the refined DR3 calculation, the star clears the ridge for 0.448 s before the dip. The maximum clearance is 7.7 m and the ray then penetrates just 0.50 m inside the outline. Both distances are smaller than the 10.3 m Fresnel length at 550 nm, the scale over which diffraction changes the intensity near the edge. Appleton saw no flash on frame review. To infer whether the calculated pair should have been visible would require predicting the [diffracted light](../docs/graze_geometry.md#illumination-and-the-recorded-signal) integrated over each 20 ms exposure. Agreement in the number of dark intervals alone cannot select a stellar solution.

## Reproduce the comparison

From the checkout, run the [fixed-site test](../tests/test_observed_contacts.py) for 03:28:55–03:32:00 UTC. It checks the vacuum and standard-air DR3 sequences at the original resolution. The refinement and catalogue substitutions above are separate sensitivity trials.

```sh
python -m limbward.fetch --event benchmarks/tunstall-2019.json
python tests/test_observed_contacts.py Tunstall
```
