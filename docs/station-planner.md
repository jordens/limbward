# Limbward observer manual

## Read a field sheet

Check your station, coordinates and aperture height. Select a contact time for UTC and the crossing on the limb, timeline and terrain map.

Select the second R in [Berlin B’s sheet](https://jordens.github.io/limbward/). The [saved project](../events/berlin.project.json) predicts this flash on 2026-12-30.

| Contact | Seconds from 02:19 UTC | UTC |
|---|---:|---|
| R · reappearance | 63.964 | 02:20:03.964 |
| D · disappearance | 64.897 | 02:20:04.897 |

Compare the **0.933 s** flash with your exposure. **Peak −4.0 m** (skyline minus ray) means the star clears the ridge by at most 4 m. [What affects the recorded contrast?](graze_geometry.md#illumination-and-the-recorded-signal)

Clipped intervals give minimum durations.

## Resume a project

- Reopen from **Saved projects**. **Save project** updates the file. **Save as…** switches files.
- Use **Open event or project…** for other files. The first save of `event.json` creates `event.project.json`. Uploads open as copies.
- From a sheet, **Download project** recovers the issued prediction. **Recalculate** uses current data. [Replay the original](data-acquisition.md#tracing-an-issued-prediction) to check the issued times.

## Find a graze

- [Calendar](https://jordens.github.io/limbward/calendars/) → zoom to your region → select a track → **Download event for Scout**.
- **New project** → star and approximate UTC. Check the [catalogue and component](data-acquisition.md#choose-an-event).

## Place stations

1. Select a stretch in Scout. Check a road crossing with a local transect.
2. Choose the station count and **Automatic** terrain. **Global** can miss brief flashes.
3. **Place stations and predict contacts**. Drag pins or edit coordinates and choose **Apply**. Names stay fixed as rows reorder by ray height.
4. Check sightlines and [heights](data-acquisition.md#station-coordinates-and-heights-in-external-views). Moving a pin updates estimated heights. Measured heights stay fixed.
5. Save the project. Select each station and download its field sheet.

## Reduce a recording

[Match recorded contacts](data-acquisition.md#compare-a-recording) against the issued project. Preserve reported D/R alongside revisions. Timing residuals are observed minus calculated.
