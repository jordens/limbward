<a href="https://commons.wikimedia.org/wiki/File:Old_view_moon.jpg"><img align="right" width="144" src="docs/lunar-day.jpg" alt="Lunar Day (1879), showing jagged peaks and a crater under a starry sky"></a>

# Limbward

When the Moon passes in front of a star, the star usually disappears once and reappears once. In a **grazing occultation**, the star skims the Moon’s apparent edge, or limb. It can disappear behind one ridge, shine through a valley and vanish behind the next ridge, all in a few seconds.

Moving a telescope even a short distance changes which ridges block the star. Limbward uses lunar elevation maps to predict the sequence at each observing site. You can compare sites before setting up, give each observer a field sheet and check the predictions against recordings afterwards.

**[Regional graze calendars](https://jordens.github.io/limbward/calendars/) · [Example field sheet](https://jordens.github.io/limbward/field-sheet.html) · [Observer manual](docs/station-planner.md)**

The calendars and field sheets open in a browser. Install the planner to choose your own sites.

## Run the planner

Download a [release](https://github.com/jordens/limbward/releases) for your platform. To try an unreleased version, use the artifacts from a [manual build](https://github.com/jordens/limbward/actions/workflows/test.yml?query=event%3Aworkflow_dispatch).

- **Windows x64.** Run the installer and open Limbward from Start.
- **Linux.** Install the Python wheel with `pipx install ./limbward-0.1.0-py3-none-any.whl`, substituting the downloaded filename. Launch it with `limbward --open`.

The planner opens in your browser. For the included event, choose **Open saved prediction** to inspect the times for seven telescopes. Together these stations form an **array**. Choose **Plan another array** to try different locations, or [find a graze](docs/station-planner.md#find-a-graze) for your own observation. Make the first prediction while online so the planner can download any missing data.

### Run from a checkout

With Python 3.11 or later, run the commands for your platform from the repository root.

Windows PowerShell

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python -m pip install -e .
.\.venv\Scripts\limbward --open
```

Linux or macOS

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/limbward --open
```

The terminal shows the address if you close the tab. Press Ctrl+C in the terminal to quit.

## How reliable are the predictions?

In comparisons with video recordings, the fine lunar terrain grid reproduced many brief reappearances that the coarse grid missed. Even the fine grid can miss a short disappearance and merge two flashes into one. The [observational comparisons](https://github.com/jordens/limbward/blob/main/benchmarks/README.md) examine both the sequence of events and the timing of individual crossings.

## Reference

- [Planning examples](events/README.md) · [Resume a saved project](docs/station-planner.md#resume-a-project) · [Reduce a recording](docs/station-planner.md#reduce-a-recording)
- [Prepare offline data, run a batch prediction or trace an issued forecast](docs/data-acquisition.md)
- [Geometry and numerical methods](docs/graze_geometry.md) · [Comparing lunar profiles](docs/profile-conventions.md)
- [BSD 2-Clause licence](LICENSE) · [Third-party notices](NOTICE.md)

## Development checks

In the activated checkout environment, run

```sh
python -m pip install --group lint
npm ci
python -m limbward.fetch
python -m unittest discover -s tests
npx playwright install --no-shell chromium
npm run test:browser
```

Run a [recording comparison](benchmarks/observations.md) when a change could affect its scientific conclusion.

Set `CHROME_BIN` to use an installed Chromium. Run `npm run review:complexity` to find long parameter lists and branching hotspots.
