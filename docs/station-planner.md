# Limbward observer manual

During a graze, a star appears to skim the edge of the Moon. As the Moon moves, one ridge can hide the star and the next valley can reveal it. A telescope a little farther across the path may see the star pass behind both ridges without ever clearing the valley between them. Each observing position is a **station** with its own prediction.

## Read a field sheet

Open the station’s HTML file in a browser, even offline. Check the station name and coordinates at the top. On the station map you can inspect other pins while keeping your own prediction in view.

The star stays clear from a reappearance (**R**) until the next disappearance (**D**). It stays dark from that disappearance until it reappears again. Each change is a **contact**. Read a row across to see when the contact occurs and how long the following interval lasts. If the star is already hidden at the start of the prediction window or still hidden at the end, the sheet gives only a minimum duration for that dark interval.

Times count in seconds from the UTC printed above the table and continue past 60. Select a time to see the full UTC and highlight that contact on the timeline, lunar profile and terrain map. Coloured bars on the timeline show when the star should be hidden. The profile shows why.

### Will a flash show up in the recording?

Check both **Duration** and **Peak**. A brief flash may occupy only a fraction of a video exposure, so the camera averages its light with the surrounding darkness. If the star is bright enough, shorter exposures can give you several frames across the flash.

Even a long flash can be faint. On the profile, zero height follows your line of sight to the star. The lunar skyline rises above zero when it blocks the star and drops below zero when the star clears it. **Peak** gives the greatest sampled separation during the interval, in metres at the Moon, with the same sign as the skyline. A small negative value means the star barely clears the terrain. Diffraction near the edge can reduce the contrast of a shallow flash or dip. The sheet flags these intervals with **†**. [How the recorded signal forms](graze_geometry.md#illumination-and-the-recorded-signal)

An asterisk (\*) beside **Duration** warns that changing the assumed ridge height made at least one contact impossible to follow. The interval may disappear or extend beyond the prediction window. Allow extra recording time around it.

Try the [example field sheet](https://jordens.github.io/limbward/field-sheet.html). Select the second **R**. The star reappears at 02:20:03.964 UTC and disappears again 0.933 s later. At the sampled peak of −4.0 m, the line of sight clears the terrain by just four metres. The flash lasts nearly a second, yet its contrast may be low.

## Find a graze

The calendar shows where the star would just touch the edge of a smooth Moon. The actual ridges and valleys shift the crossings, so use the track to choose a region and the [planner](../README.md#run-the-planner) to choose telescope positions.

1. Open a [regional calendar](https://jordens.github.io/limbward/calendars/) and zoom to your area. The table follows the map. Select a point on a track to see the approximate UTC of closest approach there.
2. Choose **Download event for Scout**. In the planner, choose **Open event or project…** and select the downloaded JSON file.
3. In **Scout**, click a stretch of the track where you could set up, such as a road crossing. Enter the number of stations. Leave lunar terrain on **Automatic** to use the fine grid where available. A narrow valley can disappear in the coarse **Global** preview. Choose **Place stations and predict contacts**.

If you already know the star and approximate UTC, start with **New project** and enter the [star identifier](data-acquisition.md#choose-an-event) and time to reach Scout directly.

## Place stations

With several telescopes you can sample different heights along the lunar edge by spreading the stations across the track. Compare the proposed timelines. If all the stations see nearly the same sequence, try moving one farther across the track. A single dark interval at one station can split into two at another, revealing a valley between ridges.

Drag a pin to an accessible spot to recalculate the prediction there. You can also edit the coordinates and choose **Apply**. Follow the station by name as the rows reorder.

The shared lunar profile lines up stations by position around the Moon’s edge. Different stations may reach that position at different times. Use each station’s own contact table for UTC.

Check the **aperture height** at each site. This is the height of the telescope’s optical axis above the WGS84 reference ellipsoid. Heights above sea level use a different zero and need [conversion](data-acquisition.md#station-coordinates-and-heights-in-external-views). Limbward adds the instrument height to the mapped ground elevation and updates the estimate when you move the pin.

If **Terrain height** shows a dash, check the aperture height before relying on the times. Without a local estimate or manual entry, the planner uses the event’s reference height. Enter the measured aperture height if you have it. A manual height stays fixed when you move the pin. Choose **Use terrain + … m** to resume automatic estimates.

The dashed sightline on the station map points toward the star. Check that direction from the observing position for trees, buildings and other obstructions. The planner can check mapped obstacles only where it has local surface data.

Save the project to keep the stations together. Select each station in turn and download its field sheet for the observer.

## Resume a project

On the Events page, reopen the original from **Saved projects** to continue editing it in place. You can also use **Open event or project…** to open a `.project.json` file directly. Opening a plain event this way creates a separate project on first save. Uploading through a browser file picker works on a copy.

If the planner can show only the saved prediction, you can still read the issued times. To edit the stations, use the offered recalculation. For a comparison with a recording, keep the prediction that the observers took into the field. **Download project** on their sheet recovers that [issued prediction](data-acquisition.md#tracing-an-issued-prediction).

## Reduce a recording

First compare the order of disappearances and reappearances. A missing flash can put every later row out of step. [Match the recorded contacts](data-acquisition.md#compare-a-recording) to the issued prediction, keeping the original D or R alongside any revised interpretation.

For a matched contact, the timing residual is observed UTC minus calculated UTC. A positive residual means the contact occurred later than predicted. Even without a match, you can test whether the model puts the star above or behind the lunar skyline at the recorded instant.
