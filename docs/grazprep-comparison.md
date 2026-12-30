# What can we compare with GRAZPREP 5.19?

The [South Leigh recordings](../benchmarks/README.md#how-close-are-the-contact-times) let us score two historical GRAZPREP forecasts. Can the current distribution explain why predictions differ? For one event we can identify the stellar solution in the annual files and measure how much changing that input moves contacts in Limbward. For the lunar orbit and terrain, the files identify samples but leave open how the program combines them at a telescope.

**There is no matched 5.19 station forecast in this comparison.** The measurements below constrain possible sources of differences. They cannot establish a timing error for 5.19.

## Which stellar solution does the event use?

For the 30 December 2026 graze of SAO 138464 near Berlin, three sources give different kinds of evidence. The v5.1 manual describes Gaia Data Release 2 (DR2) where available. Resources in the 5.19 executable mention DR3 catalogue preparation. The Europe 2026 event pack lets us check the star itself. [Author’s download page](http://www.grazprep.com/) · [5.19 package](http://www.grazprep.com/index_htm_files/GRAZPREP%20Setup%205.19.zip) · [Riedel’s 2025 catalogue description](https://www.iota-es.de/JOA/JOA2025_1.pdf#page=20)

The annual GG0 record and expanded XZ80 catalogue both contain Gaia identifier `3599492076508072704` and the same pair of numbers, 11.897791918223724 and −3.7768588558841185. Read as right ascension in hours and declination in degrees, these match **DR2 propagated back to J2000** by linear proper motion to within 0.002 milliarcseconds. The XZ record independently gives the DR2 reference epoch 2015.5, parallax of 4.735958445929889 milliarcseconds and declination motion of −4.53695908889267 arcseconds per century. [Gaia DR2 source query](https://gea.esac.esa.int/tap-server/tap/sync?REQUEST=doQuery&LANG=ADQL&FORMAT=csv&QUERY=SELECT%20source_id,ref_epoch,ra,dec,pmra,pmdec,parallax,radial_velocity%20FROM%20gaiadr2.gaia_source%20WHERE%20source_id%3D3599492076508072704)

This identifies the catalogue solution stored for this star. It leaves open which terms the program applies to produce the apparent ray at the telescope. We can nevertheless test how much the *choice of catalogue solution alone* matters by changing it in a single calculation.

## How far does that move the contacts?

At the event’s reference aperture at 02:15:00 UTC, substituting [DR3](../events/berlin.json) for DR2 in Limbward moved the stellar ray 1.44 m inward and 3.67 m counterclockwise in the Moon-centred plane. Whether this delays a disappearance or advances it depends on the local slope and the ray’s speed across the outline. A displacement along the limb can carry the ray from a ridge to a gap. [station calculation](graze_geometry.md#the-station-prediction)

For the timing test we used one telescope in the same project, station D, at 78.5 m ellipsoidal height (DGM1 ground plus 1 m). We followed each of its ten contacts through three substitutions. The sign of a shift is the trial UTC minus the baseline UTC.

| Single change in Limbward | Mean absolute shift over ten contacts | Range of signed shifts |
|---|---:|---:|
| DR3 minus DR2 | 6.8 ms | −13.6 to +5.1 ms |
| DR4 minus DR2 | 10.3 ms | Unreported |
| Standard air minus vacuum, both DR3 | 36.5 ms | −59.3 to +43.0 ms |

The catalogue change preserved every contact and moved some in opposite directions. The atmosphere trial gives a useful scale for comparison. At this station its mean absolute effect exceeded that of either catalogue change. GRAZPREP’s 0.6° horizon display adjustment (§22) does not tell us which [atmospheric correction](https://academic.oup.com/mnras/article-pdf/187/1/41/3785467/mnras187-0041.pdf) enters the contact calculation. At another site even the sequence can change, as the [Tunstall replay](../benchmarks/tunstall.md#what-changes-the-prediction) illustrates.

Each trial used a 300 s scan centred on 02:19:26.225545 UTC, the project’s hash-verified terrain and JPL kernels, and the same forecast Earth orientation (IERS data version `0.2026.12.7.0.34.41`). The saved project used `0.2026.11.30.0.36.9`, so reopening it alone does not reproduce the trials. Refining the scan from 50 to 10 ms changed each reported mean absolute shift by less than 0.5 ms. [Station coordinates and saved inputs at the time of the comparison](https://github.com/jordens/limbward/blob/21e321feaacc3230710c92b869d40cc4b5af0706/events/berlin.project.json)

## Can we isolate a lunar position difference?

At a tabulated time, yes. Subtract the Earth’s position from the Moon’s in the GRAZPREP DE431 tables. Compare that geocentric vector with the geometric J2000 vector from DE440s at the same instant in Barycentric Dynamical Time (TDB). At midnight TDB on the two South Leigh dates the three-dimensional differences were **1.12 m on 5 February 2017** and **1.22 m on 27 February 2020**. [Kernel identities](../limbward/fetch.py)

The file layout makes this check reproducible. Positions are little-endian binary64 XYZ triples in astronomical units. `BARY1MOON` and `BARY1EART` each hold 33,249 daily samples from 1 January 1940. The corresponding `BARY8` tables hold 61,441 three-hour samples from 1 January 2010. Both grids begin at midnight TDB. Every eighth fine lunar sample matches the daily sample over the full overlap.

Between samples the interpolation matters. At 01:30 TDB on 5 February 2017, midway between entries, linear interpolation gives a difference of 43.3 km from DE440s. Four-point cubic interpolation with weights (−1, 9, 9, −1)/16 gives 8.15 m. These two examples use the **same table**. Without knowing the runtime interpolant, neither result measures the program’s position error at a contact.

## Does the profile spacing predict a skyline error?

Büttner computed projected outlines from lunar laser altimetry (LOLA). Riedel describes their angular sampling, and Büttner’s earlier Kaguya work gives a grid of viewing directions spanning ±9° longitude and ±8° latitude in libration. [Büttner, JOA 2015, pp. 4–7](https://www.occultations.org/on/JOA/2015/JOA_1502.pdf#page=4) · [Büttner’s grids](https://www.occultations.org/on/JOA/2015/JOA_1502.pdf#page=7) · [Riedel’s LOLA sampling](https://iotaoccultations.groups.io/g/main/topic/grazprep_goes_4_0/37461285)

The 5.19 file `LOLA-Profile 128 F.DTD` contains 1,049,076,000 bytes. That fits 18,000 angles around the limb at each of 181 × 161 views with two bytes per height. On that interpretation one angular step of 0.02° spans **607 m along the reference limb**. The **60 m** in Limbward’s field calculation describes a pixel on the [lunar surface](https://pgda.gsfc.nasa.gov/products/90). Neither spacing measures an error in the radial height of a ridge.

There is a further ambiguity. At one view the highest projected point can belong to a foreground ridge, at the next to a more distant ridge. Interpolating the two maximum heights can give a different answer from projecting both ridges at the intermediate view and choosing the higher one. The executable describes two-dimensional interpolation of heights in arcseconds. The file alone establishes neither the conversion from counts to metres nor the interpolation used for a particular view.

A direct test would compare both skylines in radial metres at the same viewing direction and lunar axis angle, especially where the dominant ridge changes. The [profile conventions](profile-conventions.md) distinguish what can be recovered from a relative ruler and what needs an absolute height scale.

## What would establish a station difference?

Use an unshifted station prediction from each program. The annual table samples longitude every 10 arcminutes, and a fitted reduction can shift the profile to match observations (§20). Neither supplies the original prediction at a particular telescope.

Match the [issued inputs](data-acquisition.md#tracing-an-issued-prediction), including the telescope height datum, stellar component and time window. Compare the ray and skyline separately before matching disappearances and reappearances. This distinguishes a shift of the star relative to the Moon from a difference in the terrain outline. To measure accuracy, compare both sequences with the same recording.

The same limit applies to Occult. Herald & Gault describe a projected limb and low-altitude correction for the archive reduction. Occult’s desktop workflow offers catalogue choices, so the archive description cannot identify the inputs to a particular forecast. [Historical timings](../benchmarks/tunstall.md) support a conclusion about that forecast alone. [Herald & Gault, §§8.1–8.5](https://vizier.cfa.harvard.edu/ftp/cats/VI/132C/doc.txt) · [Occult distribution](https://www.occultations.org/sw/occult/occult4.htm) · [IOTA 2026 instructions](https://occultations.org/publications/rasc/2026/2026iotapredictions.pdf)

### Distribution examined

The installer manifest confirmed the checksums of the 15 DE431 tables, LOLA profile, expanded XZ80 catalogue and manual. The annual GG files are dated 14 December 2025 and the XZ file 23 January 2026.

| File | SHA-256 |
|---|---|
| GRAZPREP 5.19 executable | `3c2b86923babc5f9884cb8489038a5b06d9e4da88e2459fe1055ec25ecba0151` |
| LOLA profile | `b78bdeb783401815` (prefix) |
| XZ catalogue | `56a9505d01a87a7b` (prefix) |
