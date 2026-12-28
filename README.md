<a href="https://commons.wikimedia.org/wiki/File:Old_view_moon.jpg"><img align="right" width="144" src="docs/lunar-day.jpg" alt="Lunar Day (1879), showing jagged peaks and a crater under a starry sky"></a>

# Limbward

During a lunar graze, a star skims the Moon’s apparent edge (the limb). Lunar ridges can hide and reveal the star several times. Limbward helps you place telescopes and predict those contacts at each station.

- **Observing?** Open [station B’s field sheet](https://jordens.github.io/limbward/) for the Berlin graze on 2026-12-30 and [read a contact](docs/station-planner.md#read-a-field-sheet). A downloaded field sheet works offline.
- **Planning?** Browse the [2027 regional lunar graze calendars](https://jordens.github.io/limbward/calendars/) or try the [planning examples](events/README.md). [Place stations and issue field sheets](docs/station-planner.md#place-stations).
- **Have recordings?** [Compare observed contacts with the issued prediction](docs/station-planner.md#reduce-a-recording).

## Run the planner

**From a packaged build**, run the Windows x64 installer and open Limbward from Start. On Linux, run `pipx install ./limbward-0.1.0-py3-none-any.whl` with the downloaded filename, then `limbward --open`. [Manual build artifacts](https://github.com/jordens/limbward/actions/workflows/test.yml?query=event%3Aworkflow_dispatch) · [Releases](https://github.com/jordens/limbward/releases)

**From a checkout** with Python 3.11 or later, use the commands for your platform.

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

The planner opens in your browser. Choose **Open saved prediction** to inspect Berlin’s seven stations or **Plan another array** to scout new sites. The console shows the address if you close the tab. Press Ctrl+C in the console to quit.

## Reference

- [Observer manual](docs/station-planner.md) · [Resume a saved project](docs/station-planner.md#resume-a-project)
- [Prepare offline data, run a batch prediction or trace an issued forecast](docs/data-acquisition.md)
- [Geometry and numerical methods](docs/graze_geometry.md) · [Published observations and forecast comparisons](https://github.com/jordens/limbward/blob/main/benchmarks/README.md)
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

Set `CHROME_BIN` to use an installed Chromium. Run `npm run review:complexity` to find long parameter lists and branching hotspots.
