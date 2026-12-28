# Campaign data and replay

To observe offline, take the [station HTML](station-planner.md#read-a-field-sheet). To edit the array, take the project JSON. To repeat the calculation, also archive the inputs below.

## Choose an event

| Starting point | Choice |
|---|---|
| Star and approximate UTC | Add coordinates for a local stretch or leave them blank for a worldwide search. Use ZC or XZ for the lunar catalogue. Bare Gaia IDs select DR3. Specify DR4 explicitly. |
| SAO number | `SAO 138464` requests Gaia DR3 via SIMBAD. `XZ80Q SAO 138464` selects XZ80Q. Use **Compare stellar solution…** to test a different component at the same apertures. |
| [Annual table](https://occultations.org/publications/rasc/2026/nam26grz.htm) or [Occult path](https://occultations.org/publications/rasc/2024/20241127SpicaSlimit.txt) | Open the text file and check the [stellar solution](https://github.com/jordens/limbward/blob/main/benchmarks/spica-2024.json). For Occult, enter the WGS84 ellipsoidal aperture height. Limbward applies the height correction, so skip the published correction. |

To generate a regional calendar, give west, south, east and north in degrees.

```sh
limbward search --year 2027 --bbox=-12,35,45,72 --max-vmag 8 --output europe-2027.html
```

The first search downloads about 74 MiB. See `limbward search --help` for date ranges and local catalogues. [Catalogue and field definitions](https://cdsarc.cds.unistra.fr/viz-bin/cat/I/291) · [Regional benchmark](https://github.com/jordens/limbward/blob/main/benchmarks/README.md#regional-graze-search)

## Prepare a calculation

From an activated checkout environment, prepare [Paint Rock](https://github.com/jordens/limbward/blob/main/benchmarks/paint-rock-2024.json) while online. Add `--height-errors` to fetch the polar height uncertainty grid.

```sh
mkdir -p build
python -m limbward.fetch --event benchmarks/paint-rock-2024.json
```

For an editable project, run

```sh
python -m limbward.predict benchmarks/paint-rock-2024.json build/paint-rock.project.json --project-only
```

For a field sheet or [comparison plot](https://github.com/jordens/limbward/blob/main/benchmarks/observations.md#replay-a-fixed-site-comparison), generate the full numerical report.

```sh
python -m limbward.predict benchmarks/paint-rock-2024.json build/paint-rock.json
python -m limbward.planner build/paint-rock.json build/field.html
```

## Tracing an issued prediction

Check the calculation UTC and software build in `prediction.provenance` before comparing results. Recalculation with changed inputs gives a new comparison.

| Question | Evidence in the project |
|---|---|
| Which aperture and UTC? | Match an entry in `stations` by name to `prediction.stations`. Add the `dark` endpoints in seconds to `timeline_epoch`. A true `clipped` flag marks a window boundary. `epoch` is the approximate UTC used for the search. |
| How was height set? | Check `height` and `height_source`. Find survey credits in the sample’s `source` or the shared `elevation_sources`. |
| Which star? | Check `star` at its catalogue epoch (TCB Julian year for Gaia). `star.provenance.assumed` lists motion terms set to zero. Missing or nonpositive parallax gives a direction-only solution. Check propagation UTC in `prediction.provenance`. |
| Which corrections? | Check `prediction.ray_model` and any `pressure_reading` scaling the atmospheric column. Interpret the [stellar, terrain and sampling terms](graze_geometry.md#uncertainty-on-the-stellar-cut) separately. |

To replay [Berlin B](station-planner.md#read-a-field-sheet) with the issued forecast, run

```sh
python -m limbward.predict events/berlin.project.json replay.project.json --project-only
```

Replay and [reduction](#compare-a-recording) verify the issued inputs and use the daily Earth orientation values in `prediction.provenance.orientation`. The project carries the forecast and its uncertainties across data updates. New calculations in the planner use the installed tables.

Limbward retrieves missing reference kernels and public lunar crops and checks their hashes. Keep custom rasters and the original crop for offline use or if a provider revises its data. Projects without embedded Earth orientation still display saved contacts but lack the values needed for replay.

A saved aperture needs no fresh height lookup for timing. To repeat the height or obstruction check, keep the survey, geoid and any transformations. For a published path keep the original file to verify its digest and selected annual entry.

## Compare a recording

Match the IOTA 2008 report’s station link codes to the project. Use the printed target identifier.

```sh
limbward reduce expedition.project.json observations.dat --iota-target S109952 --output reduction
```

To review a classification, copy `reduction.csv` to `reviewed.csv`. Keep `station`, `observed_utc` and `reported_kind` intact. Record any revised D/R in `adopted_kind` and any reported timing tolerance in `time_accuracy_s` (seconds).

```sh
limbward reduce expedition.project.json reviewed.csv --output reviewed-reduction
```

The SVG shows ray minus skyline at every observation. Positive means the ray clears the limb. Timing residuals require [matched contacts](https://github.com/jordens/limbward/blob/main/benchmarks/observations.md#replay-a-fixed-site-comparison).

## File placement and cleanup

The planner prints its data directory at startup. Choose it with `--data PATH` or `LIMBWARD_DATA`. Otherwise a launch-directory `data/` containing a recognised kernel or global LOLA file takes precedence over the user cache. Restart after replacing inputs. Keep original surveys and campaign files backed up separately.

| Cached data | Recovery |
|---|---|
| Reference kernels and global LOLA | Fetch again while providers serve them. Transfer the global label and image together. |
| `lola60-cut-*.tif` | Rebuild from a local parent or NASA. Archive the exact crop for offline use and across encoder changes. Supply custom DEMs with the project. |
| Road GeoJSON and `*-landmarks.json` | Remove roads and their `.geojson.state` coverage file together. Exports can fetch replacements, but [Overture releases expire](https://docs.overturemaps.org/release-calendar/). |
| `.limbward-part-*` | Retry with the same cache and window to reuse resumable strips. Stop processes using the cache before clearing abandoned files. |

Sheets embed street vectors. Interactive tiles and aerial photographs need their providers. Preserve dated imagery separately if it documents access. [OSMF prohibits offline tile prefetch](https://operations.osmfoundation.org/policies/tiles/).

## Station coordinates and heights in external views

Use WGS84 ellipsoidal aperture heights. The project keeps full coordinates and the adopted height sample. A pin marked **event reference** uses the event author’s fallback height. Check it before issuing a sheet.

- **Local survey.** Supply an ellipsoidal-height GeoTIFF (EPSG:4979) ending in `-ground.tif`. Set `DATASET` and `SOURCE` for display and attribution. Optional tags are `SOURCE_URL`, `EDITION` and `GEOID`. Select a survey in the data directory with `{"scouting":{"ground":"survey-ground.tif"}}`.
- **Germany.** Outside local coverage, pins in Germany’s bounding box are sent to the [DGM1 point service](https://hoehendaten.de/api-pointrequest.html). Limbward adds the GCG2016 height anomaly to DHHN2016 ground height, then the instrument offset. [BKG, GCG2016 reference systems and conversion, §2.1](https://sgx.geodatenzentrum.de/web_public/gdz/dokumentation/eng/quasigeoid_eng.pdf#page=5)
- **Global.** Copernicus GLO-90 includes buildings and canopy. The [Open-Meteo point service](https://open-meteo.com/en/docs/elevation-api) and [native tiles](https://copernicus-dem-30m.s3.amazonaws.com/readme.html) can differ on slopes. Both require EGM2008 geoid undulation and the instrument offset. The free endpoint is for [non-commercial use](https://open-meteo.com/en/terms). Set `LIMBWARD_ELEVATION=direct` to skip Open-Meteo.

Set `LIMBWARD_ELEVATION=offline` to restrict terrestrial height lookups alone. A saved sample supports changing the instrument offset at that pin. Moving an estimated station requires a covering ground survey or a local GLO-90 tile plus [`us_nga_egm08_25.tif`](https://github.com/OSGeo/PROJ-data/blob/master/us_nga/us_nga_README.txt). A point lookup provides no neighbouring terrain. Obstruction checks require a local `*-surface.tif` along the sightline.

[Stellarium](https://github.com/Stellarium/stellarium-web-engine/blob/master/src/observer.h) receives ellipsoidal height. With local ground coverage, PeakFinder receives the offset above ground in whole metres. [KML](https://developers.google.com/kml/documentation/altitudemode) gives ellipsoidal height and source in the pin description and uses the available offset above the viewer’s terrain for placement.

For [Stellarium Desktop landscapes](https://stellarium.org/en_US/landscapes.html), choose **Export → Horizon for Stellarium** in [PeakFinder](https://www.peakfinder.com/). Pause [Stellarium Web](https://stellarium-web.org/) at closest approach. For high proper motion, check the plate epoch in the [Aladin finding chart](https://aladin.cds.unistra.fr/AladinLite/v2-doc/tutorials/interactive-finding-chart/).
