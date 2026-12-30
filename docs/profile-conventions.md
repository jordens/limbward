# Comparing lunar limb profiles

Two drawings can put a mountain at different heights and still predict the same contact. At a given telescope and time, contact occurs where the ray to the star meets the lunar outline. To compare drawings we therefore want the **signed separation of ray and skyline** on the same radial line. Reconstructing the absolute height of the mountain is a separate, more demanding measurement.

## Match the telescope and the view

For an observation, use the telescope aperture at the recorded UTC. To compare two programs, reproduce the aperture used by the other calculation, even if a better survey is available. If a height is missing, label the assumed value and repeat at the best physical height to measure its influence.

Limbward takes longitude positive east and aperture height *h* above the WGS84 ellipsoid. How to obtain *h* depends on what the station record measures.

| Recorded height | Conversion |
|---|---|
| Orthometric height *H* above mean sea level | Add the geoid undulation *N* for that vertical datum, giving *h = H + N*. |
| German DHHN2016 normal height *Hᴺ* | Add the matching quasigeoid height *ζ*, giving *h = Hᴺ + ζ*. |

Add the height of the optical axis above ground only when the record describes the ground. Keep the datum with the result.

The direction from which the telescope sees the Moon determines which ridge forms the skyline. Even at equal lunar angle, a different viewing direction in the rotating Moon’s frame (libration) can bring another ridge into view. Compare the same view at the same epoch and distinguish an original forecast from a reduction shifted to fit observations.

## Find the same point along the limb

Position angle (PA) runs east from celestial north. Axis angle (AA) runs east from **projected lunar north**. Subtract the PA of the lunar north pole from the PA of the point at the same view and epoch, reducing the result modulo 360°. Unwrap a continuous scan across 0° before interpolating. A difference of just 0.01° corresponds to 303 m along a circle of lunar radius 1,737.4 km.

Before using an angle printed on a chart, check its origin and direction. Sōma & Kato found a roughly 0.24° offset between historical Watts angles and angles measured from lunar north. Even modern charts can reverse an axis or draw the southern mountains downward. [Sōma & Kato (2002), p. 76](https://www.nao.ac.jp/contents/about/reports/publications-naoj/6-4-1.pdf#page=2)

| Chart | How to locate the ray |
|---|---|
| Sōma / NAOJ | AA can decrease to the right. Observation points give calculated angle and height at observed UTC. Check the listing for the station datum, mean-sea-level flag, stellar catalogue, ephemeris and fitted shifts. [Sōma’s example parameter listing](https://iotaoccultations.groups.io/g/main/topic/graze_report/37460764) |
| GRAZPREP | Identify the station and PA or AA grid. The time marks in §20 are seconds, with ten seconds in blue and minutes in red. Check for radial exaggeration and applied shifts. [Riedel’s distribution and manual](http://www.grazprep.com/) |
| Occult | Cusp angle starts at the named cusp and is conventionally negative on the bright limb. Vertical angle uses the local vertical. The listed central graze time need not be a contact. Use a profile export to obtain both radii. [Occult distribution](https://www.occultations.org/sw/occult/occult4.htm) |

A Limbward plot can align stations by AA. To recover the time at another station, invert that station’s own AA as a function of UTC over the shared monotone part of its scan. Equal horizontal positions can then represent different times. [Limbward geometry](graze_geometry.md)

## Put both heights on the same scale

Call the absolute radii of the ray and skyline *r* and *s*. If a chart subtracts the same reference radius *R* from both, the **clearance** is

> *C = (r − R) − (s − R) = r − s*.

Positive clearance places the ray outside the outline. The cancellation works even when the reference is a different ray height at each angle, as on a registered station plot. To recover absolute heights from that plot, add back the reference ray’s height at the **same AA**.

This gives two ways to use a printed profile.

* **Relative ruler only.** On an exaggerated GRAZPREP chart, identify the station’s ray from the UTC dots. Measure the displacement from skyline to ray along the local outward direction and calibrate it with the radial ruler. That gives a signed separation in arcseconds. The ruler cannot calibrate distances along the limb. For AA use the angle grid or an independent station scan.
* **Known zero radius.** For a chart giving angular height *y* in arcseconds positive outward above a sphere of radius *R*, the corresponding height above Limbward’s sphere of radius *R₀ = 1,737,400 m* is *R − R₀ + k y*. In the small-angle convention, *k = D π / 648000* metres per arcsecond for distance *D* in metres. Use the chart’s distance. At the standard distance of 384,400 km, *k* is 1,863.62 m per arcsecond. Sōma’s basis 99G example uses *R = 1,738,091 m*, so the zero alone contributes 691 m to both heights and nothing to their difference.

These conversions assume a common centre and projection. For a true telescope view each terrain point has its own distance because of its depth. Project each point at the station’s range and epoch before selecting the apparent skyline. A single angular scale applied afterwards cannot recover that information. [Metric and perspective profiles](graze_geometry.md#angular-coordinates-on-the-station-profile)

A historical datum can also change shape. Morrison & Appleby used 66,000 timings to show that the effective radius, shape and centre of Watts’ datum varied with libration. Systematic height errors reached 0.4 arcsec at some position angles, ruling out a single radius correction for all views. [Morrison & Appleby (1981), systematic corrections to Watts’ profiles](https://doi.org/10.1093/mnras/196.4.1013)

## Interpret the difference

A displacement of the stellar ray can move it both across and along the outline. For north and east components *N* and *E* in the same units, resolve the shift at celestial PA *P* with north up and east left.

| Component | Ray displacement |
|---|---|
| Outward | *N cos P + E sin P* |
| Clockwise | *N sin P − E cos P* |

Moving the origin instead of the ray reverses both signs. A scalar adjustment expressed again as north and east components counts only once.

Herald & Gault’s archive illustrates why a residual must carry units. Its `OC` is the calculated angular height of the star above the limb at the observed UTC in arcseconds. Its `dOC` gives the change per second. These correspond to clearance and its rate on an angular scale. [Lunar Occultation Archive VI/132C, group 11](https://cdsarc.cds.unistra.fr/viz-bin/ReadMe/VI/132C?format=html)

To obtain an observed-minus-calculated **time**, identify the crossing and subtract its predicted UTC from the recorded UTC. In contrast, to estimate the change in a **prediction** at a simple crossing, a small change in clearance gives *δt ≈ −δC / (dC/dt)*. Near tangency the rate approaches zero. Recompute the extremum and check whether both contacts still exist.

For an exchange between programs, one row per station and UTC can preserve the full comparison. Include aperture coordinates and datum, applied shifts, lunar range and libration, pole PA, AA, absolute ray and skyline radii and reference radius. Keep unshifted and fitted results separate. With only a relative ruler, report the separation the drawing supports. With raw profile counts, even that requires the physical unit per count. [GRAZPREP inputs and evidence](grazprep-comparison.md)
