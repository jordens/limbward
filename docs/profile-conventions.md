# Graze profile conversion sheet

For **observed minus calculated**, reconstruct the telescope aperture at each recorded UTC. For **program comparisons**, match the other calculation’s aperture, including height datum, geoid and instrument offset. If the height is missing, identify your proxy and repeat at the best physical height to measure sensitivity.

Limbward uses east-positive longitude and WGS84 ellipsoidal aperture height. The station plot measures skyline above the reference ray. Absolute profile heights use a sphere of radius R₀ = 1,737,400 m.

## What does the source show?

| Source | Check before reading a value |
|---|---|
| Sōma / NAOJ | Read the datum, MSL flag, catalogue, ephemeris and fitted shifts in the parameters. Axis angle (AA) runs east from projected lunar north. It can decrease to the right. Check the mean radius (1,738,091 m in the basis 99G example) and distance for the arcsecond scale. Observations appear at the calculated AA and height at observed UTC. |
| GRAZPREP | Identify the station, position angle (PA, east from celestial north) or AA grid, radial exaggeration and applied shifts. §20 marks seconds, ten seconds (blue) and minutes (red). The radial ruler gives relative arcseconds. Check for a mean-limb zero. |
| Occult | Match the listed site and distinguish central graze time from a contact. Cusp angle starts at the named cusp and is conventionally negative on the bright limb. Vertical angle uses the local vertical. Request a profile export for ray and skyline heights. |

Some southern-limit charts draw mountains downward. Count D and R separately. In the [Paint Rock reduction](https://github.com/jordens/limbward/blob/main/benchmarks/observations.md#spica) one “event” spans two contacts.

## Conversions

Before converting a historical profile, identify the surface that defines zero height. Morrison & Appleby used 66,000 occultation timings to show that the effective radius, shape and centre of Watts’ datum varied with libration, producing systematic height errors up to 0.4 arcsec at some position angles. A constant radius offset alone cannot register those charts over all views. [Morrison & Appleby (1981), systematic corrections to Watts’ profiles](https://doi.org/10.1093/mnras/196.4.1013)

Herald & Gault’s archive illustrates why the units of a residual matter. Its `OC` is the star’s calculated angular height above the limb at the observed UTC (arcseconds). Its `dOC` gives the change for a one-second shift (arcseconds per second). The corresponding Limbward quantities are clearance and its time derivative. A residual in seconds additionally requires an identified crossing. [Lunar Occultation Archive VI/132C, group 11](https://cdsarc.cds.unistra.fr/viz-bin/ReadMe/VI/132C?format=html)

The interchange convention at 384,400 km gives one reproducible angular unit across events. For a telescope-view angle, project each terrain point using its signed depth and the station range at its UTC before selecting the apparent skyline. [Metric and perspective profiles](graze_geometry.md#angular-coordinates-on-the-station-profile)

| From → to | Operation and scope |
|---|---|
| MSL telescope height → ellipsoidal aperture | For orthometric height use **h = H + N** with the geoid undulation for that vertical datum. For German DHHN2016 normal height use **h = Hᴺ + ζ** with the matching quasigeoid. Add ground-to-axis height only if the input describes ground. Record the vertical datum used for the conversion. |
| Angular height → Limbward absolute metres | In the small-angle convention, **h = (R_external − R₀) + k y** for external height *y* in arcsec, positive outward. **k = D π / 648000** in m/arcsec for distance *D* in metres. Use the event’s topocentric distance for apparent arcseconds, or the specified standard distance for normalized heights. For 384,400 km, k = **1,863.62 m/arcsec**. Changing the reference sphere alone adds a constant to both ray and skyline and cancels in their separation. This conversion assumes a common centre, view and radial coordinate. |
| PA → AA | Subtract the PA of the **projected lunar north pole** at the same epoch and view, modulo 360°. Unwrap a continuous scan before interpolation. At radius 1,737.4 km, 0.01° spans **303 m along the limb**. For historical charts, identify the angle system first. Sōma & Kato found a roughly 0.24° offset between Watts angles and angles measured from lunar north. [Sōma & Kato (2002), p. 76](https://www.nao.ac.jp/contents/about/reports/publications-naoj/6-4-1.pdf#page=2) |
| Celestial north/east shift → outward/clockwise | For the **ray** at celestial PA *P*, with E positive east, **out = N cos P + E sin P**, **clockwise = N sin P − E cos P**. North is up and east is left. Convert both components with the same angular scale first. A displacement of the coordinate origin reverses sign in ray-relative coordinates. A scalar radial adjustment and its N/E decomposition count once. |
| Registered station plot → absolute profile | At the **same AA**, add the reference ray’s absolute height back to both plotted curves. To recover another station’s actual UTC, invert its own monotone AA(t) over the shared range. A common horizontal display position can represent different UTCs at the two stations. |
| GRAZPREP profile counts → metres | Conversion requires the physical unit per count, zero radius and interpolation rule for that table. The angular spacing gives the distance between outline samples. |
| Exaggerated GRAZPREP image → relative height | Calibrate the local radial vector from the printed ruler and the ray from identified station UTC dots. Measure ray-to-skyline displacement **along that vector**. Converting to AA requires an angle grid or an independent station AA(t). One UTC anchor and one radial ruler do not determine an absolute profile, nor an isotropic pixel-to-metre transform. |
| Ray and skyline → residual | **Clearance = ray radius − skyline radius** at identical aperture, view and UTC. Positive means clear. Compare skylines at matched AA and view in radial metres. For an identified ordinary crossing only, a small clearance perturbation gives **δt ≈ −δclearance / clearance rate**. Near a tangency compare the recomputed extremum and the survival of the interval. |

A profile interchange uses one row per station and UTC with input coordinates, aperture datum, applied shifts, lunar range and libration, pole PA, AA, absolute ray radius, absolute skyline radius and reference radius. Keep unshifted and adjusted reductions identifiable. [Limbward geometry](graze_geometry.md) · [GRAZPREP inputs and evidence](grazprep-comparison.md) · [Riedel’s distribution and manual](http://www.grazprep.com/) · [Sōma’s example parameter listing](https://iotaoccultations.groups.io/g/main/topic/graze_report/37460764) · [Occult distribution](https://www.occultations.org/sw/occult/occult4.htm)
