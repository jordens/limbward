# Limbward observer manual

## Read a field sheet

Check your station, coordinates and aperture height.

Select the second R in [Berlin B’s sheet](https://jordens.github.io/limbward/field-sheet.html) to see its UTC and locate it on the limb, timeline and terrain map. The [saved project](../events/berlin.project.json) predicts this flash on 2026-12-30.

| Contact | Seconds from 02:19 UTC | UTC |
|---|---:|---|
| R · reappearance | 63.964 | 02:20:03.964 |
| D · disappearance | 64.897 | 02:20:04.897 |

The star clears the ridge by at most **4.0 m**. Compare the **0.933 s** flash with your exposure. [What affects the recorded contrast?](graze_geometry.md#illumination-and-the-recorded-signal)

Clipped intervals give minimum durations.

## Resume a project

- Reopen the original from **Saved projects**. Browser uploads open as copies.
- The first save of `event.json` creates `event.project.json`.
- On a field sheet, **Download project** recovers the [issued prediction](data-acquisition.md#tracing-an-issued-prediction).

## Find a graze

- [Calendar](https://jordens.github.io/limbward/calendars/) → zoom to your region → select a track → **Download event for Scout**.
- **New project** → star and approximate UTC. Check the [catalogue and component](data-acquisition.md#choose-an-event).

## Place stations

1. Select a stretch in Scout. Check a road crossing with a local transect.
2. Choose the station count and **Automatic** terrain. **Global** can miss brief flashes.
3. Drag pins or edit coordinates after placement. Names stay fixed as rows reorder by ray height.
4. Check sightlines and [heights](data-acquisition.md#station-coordinates-and-heights-in-external-views). Moving a pin updates estimated heights. Measured heights stay fixed.
5. Save the project. Select each station and download its field sheet.

## Reduce a recording

[Match recorded contacts](data-acquisition.md#compare-a-recording) against the issued project. Preserve reported D/R alongside revisions. Timing residuals are observed minus calculated.
