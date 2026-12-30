# Limbward observer manual

During a graze, a star appears to skim the edge of the Moon. As the Moon moves, one ridge can hide the star and the next valley can reveal it. A telescope a little farther across the path may see the star pass behind both ridges without ever clearing the valley between them. Each observing position is a **station** with its own prediction.

## Read a field sheet

The organizer sends each observer a field sheet with the prediction for their telescope. Open the HTML file in a browser, even offline. Check the station name and coordinates at the top. On the station map you can inspect other pins while keeping your own prediction in view.

Use **Prediction window** to plan the recording. If the star is already hidden at the start or still hidden at the end, record beyond that boundary to catch the missing contact.

Each change in visibility is a **contact**. A disappearance (**D**) begins a dark interval. A reappearance (**R**) ends it. If the star disappears again, the brief opening between R and D is a **flash**.

Read a row across to see the contact time and how long the following interval lasts. Times count in seconds from the UTC printed above the table and continue past 60. If the prediction starts or ends with the star hidden, the sheet can give only a minimum duration for that dark interval.

Select a time to see the full UTC and highlight the contact on the timeline, lunar profile and terrain map. Coloured bars on the timeline show when the star should be hidden. The profile shows why.

### Will a flash show up in the recording?

Check both **Duration** and **Peak**. A brief flash may occupy only a fraction of a video exposure, so the camera averages its light with the surrounding darkness. If the star is bright enough, shorter exposures can give you several frames across the flash.

Even a long flash can be faint. On the profile, zero height follows your line of sight to the star. The lunar skyline rises above zero when it blocks the star and drops below zero when the star clears it. **Peak** gives the greatest sampled separation during the interval, in metres at the Moon, with the same sign as the skyline. A small negative value means the star barely clears the terrain. Light diffracts around the edge, so a shallow flash or dip may have low contrast. A **†** beside **Peak** flags a small separation. [How the recorded signal forms](graze_geometry.md#illumination-and-the-recorded-signal)

Try the [example field sheet](https://jordens.github.io/limbward/field-sheet.html). Select the second **R**. The star reappears at 02:20:03.960 UTC and disappears again 0.944 s later. At the sampled peak of −4.4 m, the line of sight clears the terrain by just four metres. The flash lasts nearly a second, yet its contrast may be low.

Even the existence of a short interval can depend on the assumed ridge height. An asterisk (\*) beside **Duration** means that when Limbward varied that height, it could no longer follow both contacts. They may merge, or one may move outside the prediction window. Allow extra recording time around the predicted interval.

## Find a graze

If you’re choosing where to observe, start with the calendar. Each track shows where the star would just touch the edge of a smooth Moon. Ridges and valleys shift the crossings, so use the track to choose a region and the [planner](../README.md#run-the-planner) to choose telescope positions.

1. Open a [regional calendar](https://jordens.github.io/limbward/calendars/) and zoom to your area. The table follows the map. Select a point on a track to see the approximate UTC of closest approach there.
2. Choose **Download event for Scout**. This saves the star, approximate time and starting location in a JSON file. In the planner, choose **Open event or project…** and select that file.
3. In **Scout**, click a stretch of the track where you could set up, such as a road crossing. Enter the number of stations. Leave lunar terrain on **Automatic** to use the fine grid where available. A narrow valley can disappear in the coarse **Global** preview. Choose **Place stations and predict contacts**.

If you already know the star and approximate UTC, start with **New project** and enter the [star identifier](data-acquisition.md#choose-an-event) and time to reach Scout directly.

## Place stations

With several telescopes you can sample different heights along the lunar edge by spreading the stations across the track. Compare the proposed timelines. If all the stations see nearly the same sequence, try moving one farther across the track. A single dark interval at one station can split into two at another, revealing a valley between ridges.

Drag a pin to an accessible spot to recalculate the prediction there. You can also edit the coordinates and choose **Apply**. Follow the station by name as the rows reorder.

To see which valley two telescopes sample, compare their tracks on the shared lunar profile. It lines them up by position around the Moon’s edge. The two telescopes may reach that position at different times, so use each station’s own contact table for UTC.

Check the **aperture height** at each site. This is the height of the telescope’s optical axis above the WGS84 reference ellipsoid. Heights above sea level use a different zero and need [conversion](data-acquisition.md#station-coordinates-and-heights-in-external-views). Limbward adds the instrument height to the mapped ground elevation and updates the estimate when you move the pin.

If **Terrain height** shows a dash, check the aperture height before relying on the times. Without a local estimate or manual entry, the planner uses the event’s reference height. If you surveyed the site with GNSS, correct the antenna position for the horizontal and vertical offsets to the telescope aperture. Enter the resulting coordinates and height. A manual height stays fixed when you move the pin. Choose **Use terrain + … m** to resume automatic estimates.

The dashed sightline on the station map points toward the star. Check that direction from the observing position for trees, buildings and other obstructions. The planner can check mapped obstacles only where it has local surface data.

Save the project to keep the stations together. Select each station in turn and download its field sheet for the observer. Each sheet includes a copy of the project, so you can later recover the prediction the observer used.

## Resume a project

On the Events page, reopen the original from **Saved projects** to continue editing it in place. You can also use **Open event or project…** to open a `.project.json` file directly. Opening a plain event this way creates a separate project on first save. Uploading through a browser file picker works on a copy.

If the planner can show only the saved prediction, choose **Recalculate** to edit the stations. At an unchanged aperture, the [comparison](data-acquisition.md#investigate-a-difference-between-predictions) shows how the new prediction changes the timing and visibility. For a comparison with a recording, choose **Download project** on the observer’s sheet to recover the [issued prediction](data-acquisition.md#tracing-an-issued-prediction).

## Reduce a recording

First compare the order of disappearances and reappearances. A missing flash can put every later row out of step. [Match the recorded contacts](data-acquisition.md#compare-a-recording) to the issued prediction, keeping the original D or R alongside any revised interpretation.

For a matched contact, the timing residual is observed UTC minus calculated UTC. A positive residual means the contact occurred later than predicted. Even without a match, you can test whether the model puts the star above or behind the lunar skyline at the recorded instant.
