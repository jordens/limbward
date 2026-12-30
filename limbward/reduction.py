"""Compare recorded contacts with the apertures and UTCs in an issued project."""

import argparse
import csv
import warnings
from itertools import groupby, pairwise
from pathlib import Path
from shutil import copyfile, rmtree

import numpy as np
import spiceypy as spice
from astropy import units as u
from astropy.time import Time
from astropy.utils import iers

from .campaign import (
    contact_indices,
    editable_project,
    numerical_warnings,
    read_project,
    sampling_settings,
)
from .comparison import comparison_figure
from .fetch import KERNELS, astronomy_inputs, default_data_directory
from .geometry import pressure_ratio, propagated_star
from .identity import generator
from .observations import observed_profile
from .preparation import resolve_terrain
from .provenance import replay_astronomy
from .terrain import TerrainUnavailable, load_terrain


def iota_contacts(lines, target):
    """D/R rows of an IOTA 2008 lunar report, selected by its catalogue designator."""
    for line in lines:
        if not line[:4].isdigit() or "".join(line[18:25].split()) != target:
            continue
        if line[26:27] not in ("D", "R"):
            continue
        year, month, day, hour, minute = (
            int(line[i:j]) for i, j in ((0, 4), (4, 6), (6, 8), (8, 10), (10, 12))
        )
        utc = f"{year:04}-{month:02}-{day:02}T{hour:02}:{minute:02}:{float(line[12:18]):06.3f}Z"
        yield {
            "station": line[59],
            "observer": line[60],
            "observed_utc": utc,
            "reported_kind": line[26],
            "time_accuracy_s": line[37:42].strip(),
        }


def match_contacts(times, kinds, predicted, phases, gate):
    """Most ordered same-kind matches within the gate, then least total absolute O−C."""
    m, n = len(times), len(predicted)
    back = np.zeros((m + 1, n + 1), dtype=np.int8)
    previous = [(0, 0.0)] * (n + 1)
    for i, t in enumerate(times, 1):
        row = [(0, 0.0)]
        for j, p in enumerate(predicted, 1):
            options = [(previous[j], 1), (row[-1], 2)]
            if kinds[i - 1] == phases[j - 1] and abs(t - p) <= gate:
                count, score = previous[j - 1]
                options.append(((count + 1, score - abs(t - p)), 3))
            score, back[i, j] = max(options)
            row.append(score)
        previous = row
    result = {}
    while m and n:
        direction = back[m, n]
        if direction == 3:
            result[m - 1] = n - 1
        m -= int(direction != 2)
        n -= int(direction != 1)
    return result


def matched_groups(rows, stations, issued, epoch, gate):
    def key(row):
        return row["station"], row.get("observer", "")

    for (name, observer), group in groupby(sorted(rows, key=key), key=key):
        records = sorted(group, key=lambda row: Time(row["observed_utc"]))
        obs = (Time([r["observed_utc"] for r in records]) - epoch).to_value(u.s)
        site = issued["stations"][name]
        if any(t < site["window"][0] or t > site["window"][1] for t in obs):
            raise ValueError(
                f"{name}: observation outside the issued station window. Check the target, date and project."
            )
        endpoints = contact_indices(site)
        times = np.ravel(site["dark"])[endpoints]
        phases = ["DR"[i % 2] for i in endpoints]
        kinds = [r.get("adopted_kind") or r["reported_kind"] for r in records]
        if any(k not in ("D", "R") for k in kinds):
            raise ValueError("Specify D or R for each adopted contact.")
        pairs = match_contacts(obs, kinds, times, phases, gate)
        for i, r in enumerate(records):
            r.pop("disagreement_to_next_s", None)
            r["adopted_kind"] = kinds[i]
            r["pairing_gate"] = gate
            r["calculated_utc"] = (
                (epoch + times[pairs[i]] * u.s).utc.isot + "Z" if i in pairs else ""
            )
            r["observed_minus_calculated_s"] = (
                float(obs[i] - times[pairs[i]]) if i in pairs else None
            )
        record = {
            "observer": f"{name} · {observer}"
            if observer and observer != name
            else name,
            "observed_s": obs.tolist(),
            "kinds": kinds,
            "observed_minus_calculated_s": [
                r["observed_minus_calculated_s"] for r in records
            ],
            "time_accuracy_s": [float(r.get("time_accuracy_s") or 0) for r in records],
        }
        yield dict(stations[name], epoch=epoch.isot, records=[record]), records


def hidden_duration(dark, start, end):
    """Seconds of predicted darkness inside one known recording interval."""
    return sum(max(0.0, min(end, b) - max(start, a)) for a, b in dark)


def score_recording(records, times, dark):
    """Attach disagreement to each opening contact of a complete sequence."""
    for (row, next_row), (start, end) in zip(
        pairwise(records), pairwise(times), strict=True
    ):
        if row["adopted_kind"] == next_row["adopted_kind"] or end <= start:
            raise ValueError(
                "Continuous recordings need alternating D/R contacts at distinct times. Omit --continuous for incomplete sequences."
            )
        hidden = hidden_duration(dark, start, end)
        row["disagreement_to_next_s"] = (
            end - start - hidden if row["adopted_kind"] == "D" else hidden
        )


def reduce_contacts(project, rows, directory, gate, *, continuous=False):
    """Return sampled profiles and the input rows annotated in place.

    Match each station and observer separately against issued contacts within
    `gate` seconds. An unmatched row keeps its clearance and has no timing
    residual. Only score intervals between contacts when the caller confirms
    continuous coverage. A time outside the station's prediction window raises ValueError.
    """
    event = editable_project(project)
    issued = project["prediction"]
    with (
        iers.conf.set_temp("auto_download", False),
        replay_astronomy(project, astronomy_inputs(directory)),
        spice.KernelPool([str(directory / k) for k in KERNELS]),
    ):
        epoch = Time(event["timeline_epoch"])
        epoch.precision = 6
        stations = {s["name"]: s for s in event["stations"]}
        groups = list(matched_groups(rows, stations, issued, epoch, gate))
        if not groups:
            raise ValueError("No D/R observations for this target.")
        budget = issued["provenance"]["numerical_allowances"]
        for name in dict.fromkeys(site["name"] for site, _ in groups):
            for warning in numerical_warnings(name, issued["stations"][name], budget):
                warnings.warn(warning, stacklevel=2)
        terrain = load_terrain(directory / resolve_terrain(directory, event))
        terrain.verify(event["terrain_sha256"])
        star = propagated_star(event["star"], Time(event["epoch"]))
        step = sampling_settings(event)["station_step"]
        pressure = pressure_ratio(event)
        profiles, contacts = [], []
        for site, records in groups:
            if continuous:
                score_recording(
                    records,
                    site["records"][0]["observed_s"],
                    issued["stations"][site["name"]]["dark"],
                )
            angle = profiles[0]["angle_deg"][0] if profiles else None
            profile = observed_profile(site, star, terrain, step, pressure, angle)
            profiles.append(profile)
            (report,) = profile["records"]
            for i, row in enumerate(records):
                row["ray_minus_skyline_m"] = report["ray_minus_skyline_m"][i]
                if float(row.get("time_accuracy_s") or 0):
                    row["clearance_low_m"], row["clearance_high_m"] = report[
                        "clearance_range_m"
                    ][i]
                else:
                    row.pop("clearance_low_m", None)
                    row.pop("clearance_high_m", None)
            contacts.extend(records)
    return profiles, contacts


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument(
        "observations", type=Path, help="contact CSV or IOTA 2008 text report"
    )
    parser.add_argument(
        "--iota-target", help="IOTA catalogue code and number, e.g. S138464"
    )
    parser.add_argument(
        "--output", type=Path, required=True, help="base name for the CSV and SVG"
    )
    parser.add_argument(
        "--gate",
        type=float,
        default=1.0,
        help="maximum pairing distance in seconds (default 1)",
    )
    parser.add_argument(
        "--continuous",
        action="store_true",
        help="score state disagreement between contacts in complete, uninterrupted recordings",
    )
    parser.add_argument("--data", type=Path, default=default_data_directory())
    args = parser.parse_args(argv)
    table, plot = (
        args.output.parent / (args.output.name + s) for s in (".csv", ".svg")
    )
    if args.observations.resolve() in (table.resolve(), plot.resolve()):
        parser.error("Choose an output name distinct from the observation input.")
    if not np.isfinite(args.gate) or args.gate <= 0:
        parser.error("Specify a positive finite matching distance in seconds.")
    try:
        with args.observations.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(
                iota_contacts(stream, args.iota_target)
                if args.iota_target
                else csv.DictReader(stream)
            )
        project = read_project(args.project.read_bytes())
        profiles, rows = reduce_contacts(
            project, rows, args.data, args.gate, continuous=args.continuous
        )
    except TerrainUnavailable as error:
        parser.error(
            f"{error} Use --data with the directory containing the issued terrain "
            f"({project['terrain']})."
        )
    except (OSError, KeyError, ValueError, TypeError, IndexError) as error:
        parser.error(str(error))
    figure = comparison_figure(profiles, pairing_gate=args.gate)
    credit = generator()
    figure.suptitle(project["title"])
    fields = (
        "station",
        "observer",
        "observed_utc",
        "reported_kind",
        "adopted_kind",
        "time_accuracy_s",
        "pairing_gate",
        "calculated_utc",
        "observed_minus_calculated_s",
        "ray_minus_skyline_m",
        "clearance_low_m",
        "clearance_high_m",
    )
    if args.continuous:
        fields += ("disagreement_to_next_s",)
    stage = args.output.parent / ("." + args.output.name + ".reduction-pending")
    try:
        stage.mkdir()
    except FileExistsError:
        parser.error(f"An active or interrupted reduction owns {stage}.")
    try:
        staged_table, staged_plot = stage / "contacts.csv", stage / "limb.svg"
        figure.savefig(staged_plot, metadata={"Creator": credit})
        with staged_table.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fields, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(rows)
        backup = stage / "previous.csv"
        if table.exists():
            copyfile(table, backup)
        staged_table.replace(table)
        try:
            staged_plot.replace(plot)
        except OSError:
            if backup.exists():
                backup.replace(table)
            else:
                table.unlink()
            raise
    finally:
        rmtree(stage)
    print(
        f"{sum(bool(r['calculated_utc']) for r in rows)}/{len(rows)} recorded contacts matched within {args.gate:g} s."
    )
