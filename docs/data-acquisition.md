# Campaign data and replay

An event describes the star, approximate time and reference location. As you plan the observation, the **project** keeps your station choices. Once you calculate the contacts, it also records what each observer should see. Keep the version you send to observers as the **issued prediction**. That is the baseline for [comparing a recording](#compare-a-recording).

Observers can use the [HTML field sheet](station-planner.md#read-a-field-sheet) offline and recover its project with **Download project**. The project is enough to read the saved times. To [repeat the calculation](#tracing-an-issued-prediction), you also need the astronomical and lunar terrain files.

## Choose an event

A regional track helps you decide where to travel. Predicting contacts at a particular telescope requires the position and motion of the star you will actually record. For a double star, check which component the catalogue entry describes before placing stations.

| Starting point | Choice |
|---|---|
| Star and approximate UTC | Choose **New project**. Add coordinates for a local stretch or leave them blank for a worldwide search. Use ZC or XZ for the lunar catalogue. Bare Gaia IDs select DR3. Specify DR4 explicitly. |
| SAO number | `SAO 138464` requests Gaia DR3 via SIMBAD. `XZ80Q SAO 138464` selects XZ80Q. Use **Compare stellar solution…** to test a different component at the same apertures. |
| [Annual table](https://occultations.org/publications/rasc/2026/nam26grz.htm) or [Occult path](https://occultations.org/publications/rasc/2024/20241127SpicaSlimit.txt) | Open the text file and check the [stellar solution](https://github.com/jordens/limbward/blob/main/benchmarks/spica-2024.json). Limbward applies the station height correction, so skip Occult’s published correction. |

To find events for a region from the command line, give the western, southern, eastern and northern bounds in degrees.

```sh
limbward search --year 2027 --bbox=-12,35,45,72 --max-vmag 8 --output europe-2027.html
```

The first search downloads about 74 MiB. See `limbward search --help` for date ranges and local [catalogue](https://cdsarc.cds.unistra.fr/viz-bin/cat/I/291) options. The [regional benchmark](https://github.com/jordens/limbward/blob/main/benchmarks/README.md#regional-graze-search) explains how closely the tracks agree with published paths.

## Prepare a calculation

For each station, the relevant height is that of the telescope aperture above the WGS84 ellipsoid. Enter it directly if measured. Otherwise set the instrument offset above ground and check the [source of the ground estimate](#station-coordinates-and-heights-in-external-views). In a project, `height_source` set to `reference` identifies the event author’s fallback height.

To calculate a whole array from an event file, work in the repository root with its Python environment activated. The [example input](https://github.com/jordens/limbward/blob/main/benchmarks/paint-rock-2024.json) includes stations with recorded observations so you can test the result below. Substitute your own event file with stations for a new campaign.

While online, fetch the astronomical reference files (kernels) and the lunar terrain along the path. Add `--height-errors` for the polar height uncertainty grid.

```sh
mkdir -p build
python -m limbward.fetch --event benchmarks/paint-rock-2024.json
```

The full numerical report includes the project and the geometry needed to draw a sheet or [comparison plot](https://github.com/jordens/limbward/blob/main/benchmarks/observations.md#replay-a-fixed-site-comparison). Generate the report once and pass it to the exporter.

```sh
python -m limbward.predict benchmarks/paint-rock-2024.json build/paint-rock.json
python -m limbward.planner build/paint-rock.json build/field.html
```

If you only need the editable project, use this shorter route instead.

```sh
python -m limbward.predict benchmarks/paint-rock-2024.json build/paint-rock.project.json --project-only
```

## Tracing an issued prediction

Earth orientation forecasts can change between planning and observation, shifting the predicted path. To test what observers received, replay the project with its saved daily values and uncertainties. To assess the effect of updated inputs, choose **Recalculate** in the planner and save the new comparison separately.

For a replay, give the issued project to the same prediction command. Either the full report or the project alone carries the issued inputs.

```sh
python -m limbward.predict build/paint-rock.json build/replay.project.json --project-only
```

Replay and reduction verify the inputs against the saved hashes and use `prediction.provenance.orientation` for Earth orientation. Limbward can retrieve missing reference kernels and public lunar terrain crops while the original files remain available. Archive the [data directory](#file-placement-and-cleanup) with the project to cover offline use, custom rasters and provider updates. Point `--data` at that archive if the local files differ.

If the project lacks the issued inputs, try **Download project** on the original sheet. Without the saved orientation or matching files you can still inspect the issued contacts, but any calculation with replacement data tests a new prediction.

When two results differ, first compare the calculation UTC and software build in `prediction.provenance`. Then trace the inputs in the project JSON.

| Question | Evidence in the project |
|---|---|
| Which aperture and UTC? | Match an entry in `stations` by name to `prediction.stations`. Add the `dark` endpoints in seconds to `timeline_epoch`. A true `clipped` flag marks a window boundary. `epoch` is the approximate UTC used for the search. |
| How was height set? | Check `height` and `height_source`. Find survey credits in the sample’s `source` or the shared `elevation_sources`. |
| Which star? | Check `star` at its catalogue epoch (TCB Julian year for Gaia). `star.provenance.assumed` lists motion terms set to zero. Missing or nonpositive parallax gives a direction-only solution. Check propagation UTC in `prediction.provenance`. |
| Which corrections? | Check `prediction.ray_model` and any `pressure_reading` scaling the atmospheric column. Interpret the [stellar, terrain and sampling terms](graze_geometry.md#how-reliable-is-a-contact-time) separately. |

A saved aperture needs no fresh height lookup for timing. To repeat the height or obstruction check, keep the survey, geoid and any transformations. For a published path keep the original file to verify its digest and selected annual entry.

## Compare a recording

Reduction tests the issued prediction at the instants when the observer saw the star disappear (**D**) or reappear (**R**). Use the project or full report for the actual aperture. Each observation must fall inside that station’s prediction window.

Save one row per contact in a CSV file. Copy the station name exactly from the project and give the full date and time in UTC. If several observers shared a station, add an `observer` column to keep their sequences separate.

To try this with the [example report](#prepare-a-calculation), save the following rows as `build/contacts.csv`. They mark the beginning and end of one recorded flash.

```csv
station,observed_utc,reported_kind
Dunham1,2024-11-27T10:57:27.2838Z,R
Dunham1,2024-11-27T10:57:27.6316Z,D
```

```sh
limbward reduce build/paint-rock.json build/contacts.csv --output build/reduction
```

For an IOTA 2008 report, match the station link codes to the project’s station names and specify the target identifier without spaces.

```sh
limbward reduce expedition.project.json observations.dat --iota-target S109952 --output reduction
```

Both routes produce a CSV and an SVG plot. Limbward initially adopts the reported D or R when pairing observations with predictions. To review a classification, copy the output CSV to `reviewed.csv` and put any revised D or R in `adopted_kind`, preserving `reported_kind`. Run the reduction against the same project with a distinct output name.

```sh
limbward reduce expedition.project.json reviewed.csv --output reviewed-reduction
```

### Read the residuals

The output CSV answers two different questions.

- **Where was the ray at the recorded UTC?** Every observation has a clearance in metres, ray height minus lunar skyline height. Positive means the ray cleared the limb, the opposite sign to the field sheet’s skyline height. If you give a timing tolerance in `time_accuracy_s`, the low and high columns bound the sampled clearances over that many seconds either side of the observation.
- **How early or late was this contact?** For a matched pair, observed minus calculated time (O−C) is positive when the observer saw the contact late. The pairing gate (`--gate`, default 1.000 s) limits how far apart the two times may be. Within each sequence Limbward pairs as many contacts of the same kind as possible in order, breaking ties by the smallest total absolute O−C. Clipped window boundaries cannot form pairs.

Use the SVG to locate such discrepancies along the limb. When one station scans all the relevant lunar angles monotonically, the plot uses that station’s clock to align profiles at equal angle. Otherwise it uses each station’s own times. Read actual observation UTCs from the CSV in either case.

In the example, the disappearance came about 0.070 s early. Repeat with `--gate 0.050` and that row loses its match. The calculated UTC and O−C are now blank, but the predicted ray still cleared the skyline by about 2.9 m when the observer reported the disappearance. The gate changes the association, leaving the geometric discrepancy available for investigation.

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

### From ground level to the telescope

The project keeps full coordinates and the adopted height sample. A height above sea level needs a local correction to refer it to the WGS84 ellipsoid. Limbward converts heights from the built-in providers before adding the instrument offset. For your own survey, apply the correction for its vertical datum before importing the data.

- **Local survey.** Supply an ellipsoidal-height GeoTIFF (EPSG:4979) ending in `-ground.tif`. Set `DATASET` and `SOURCE` for display and attribution. Optional tags are `SOURCE_URL`, `EDITION` and `GEOID`. Select a survey in the data directory with `{"scouting":{"ground":"survey-ground.tif"}}`.
- **Germany.** Outside local coverage, pins in Germany’s bounding box are sent to the [DGM1 point service](https://hoehendaten.de/api-pointrequest.html). Limbward adds the GCG2016 height anomaly to DHHN2016 ground height, then the instrument offset. [BKG, GCG2016 reference systems and conversion, §2.1](https://sgx.geodatenzentrum.de/web_public/gdz/dokumentation/eng/quasigeoid_eng.pdf#page=5)
- **Global.** Copernicus GLO-90 includes buildings and canopy. The [Open-Meteo point service](https://open-meteo.com/en/docs/elevation-api) and [native tiles](https://copernicus-dem-30m.s3.amazonaws.com/readme.html) can differ on slopes. Both require EGM2008 geoid undulation and the instrument offset. The free endpoint is for [non-commercial use](https://open-meteo.com/en/terms). Set `LIMBWARD_ELEVATION=direct` to skip Open-Meteo.

Set `LIMBWARD_ELEVATION=offline` to prevent online terrestrial height lookups. You can still change the instrument offset at a saved pin because the project holds its surface sample. To estimate height at a new position offline you need a covering ground survey or a local GLO-90 tile plus [`us_nga_egm08_25.tif`](https://github.com/OSGeo/PROJ-data/blob/master/us_nga/us_nga_README.txt).

### Check the view from the aperture

A point lookup tells you nothing about obstacles between the telescope and the star. With a local `*-surface.tif` covering the sightline, Limbward samples obstacles from 5 to 200 m away. Check the view at the site for anything outside that range or missing from the survey.

[Stellarium](https://github.com/Stellarium/stellarium-web-engine/blob/master/src/observer.h) receives ellipsoidal height. With local ground coverage, PeakFinder receives the offset above ground in whole metres. [KML](https://developers.google.com/kml/documentation/altitudemode) gives ellipsoidal height and source in the pin description and uses the available offset above the viewer’s terrain for placement.

To preview the distant horizon in [Stellarium Desktop](https://stellarium.org/en_US/landscapes.html), choose **Export → Horizon for Stellarium** in [PeakFinder](https://www.peakfinder.com/). For a view of the star field, pause [Stellarium Web](https://stellarium-web.org/) at closest approach. A fast-moving star may have shifted since the photograph in the [Aladin finding chart](https://aladin.cds.unistra.fr/AladinLite/v2-doc/tutorials/interactive-finding-chart/), so check the plate epoch before identifying it.
