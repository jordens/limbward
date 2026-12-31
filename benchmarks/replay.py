"""Measure fixed-site timing residuals on native terrain, independently of unit tests."""

import argparse
import csv
import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import spiceypy as spice
from astropy import units as u
from astropy.time import Time
from astropy.utils import iers

from limbward.campaign import sampling_settings
from limbward.clearance import INTERPOLATION_TOLERANCE
from limbward.fetch import KERNELS, default_data_directory
from limbward.geometry import location, propagated_star, shadow_track
from limbward.preparation import scan_terrain, window_meridians
from limbward.reduction import match_contacts
from limbward.shadow import sample_limb
from limbward.station_prediction import ContactScan
from limbward.terrain import load_terrain

DATA = default_data_directory()
HERE = Path(__file__).parent


def scan_event(event, centre, half=None):
    settings = sampling_settings(event, half_window=half)
    half = settings["half_window"]
    star = propagated_star(event["star"], Time(event["epoch"]))
    windows = [
        (location(site), centre - half * u.s, centre + half * u.s)
        for site in event["stations"]
    ]
    name = scan_terrain(DATA, *window_meridians(windows, star), offline=True)
    if name is None:
        raise SystemExit(
            "Prepare the event's polar terrain with limbward.fetch --event."
        )
    return ContactScan.from_sampling(load_terrain(DATA / name), star, settings)


def compare(scan, site, centre, observed, kinds):
    passage = scan.timeline(site, centre.isot)
    curve = passage.curve
    indices = curve.contacts
    times = curve.endpoints[indices]
    phases = np.tile(["D", "R"], len(curve.dark))[indices]
    pairs = match_contacts(observed, kinds, times, phases, 1)
    residual = [observed[i] - times[j] for i, j in pairs.items()]
    track = shadow_track(
        location(site), centre + observed * u.s, scan.star, scan.pressure_scale
    )
    clearance = sample_limb(scan.terrain, track).clearance
    print(site["name"], "unresolved (s)", passage.sampling["unresolved"])
    print(
        "Predicted dark intervals (s from", centre.isot, "UTC)", np.round(curve.dark, 3)
    )
    print("Pairs within 1 s", len(pairs), "of", len(observed))
    if residual:
        print("Mean absolute O-C (s)", np.mean(np.abs(residual)))
    print(
        "Mean absolute clearance at all reported contacts (m)", np.mean(abs(clearance))
    )
    dips, gaps = curve.extrema
    print("Dip minima (m)", np.round(curve.value[dips], 3))
    print("Gap maxima (m)", np.round(curve.value[gaps], 3))
    return times, pairs


def south_leigh():
    for year in (2017, 2020):
        source = HERE / f"south-leigh-{year}"
        event = json.loads(source.with_suffix(".json").read_text())
        with source.with_suffix(".csv").open() as stream:
            rows = [r for r in csv.DictReader(stream) if r["observed_utc"]]
        epoch = Time(event["epoch"])
        utc = [epoch.isot[:10] + "T" + r["observed_utc"] for r in rows]
        observed = (Time(utc) - epoch).sec
        times, pairs = compare(
            scan_event(event, epoch, np.ceil(abs(observed).max() + 1)),
            event["stations"][0],
            epoch,
            observed,
            [r["contact"] for r in rows],
        )
        shared = [i for i in pairs if rows[i]["grazprep_utc"]]
        if shared:
            forecast = Time(
                [epoch.isot[:10] + "T" + rows[i]["grazprep_utc"] for i in shared]
            )
            replay = times[[pairs[i] for i in shared]]
            print("Shared contacts", len(shared))
            print(
                "GRAZPREP mean absolute O-C (s)",
                np.mean(abs(observed[shared] - (forecast - epoch).sec)),
            )
            print(
                "Limbward mean absolute O-C (s)",
                np.mean(abs(observed[shared] - replay)),
            )


def paint_rock():
    event = json.loads((HERE / "paint-rock-2024.json").read_text())
    epoch = Time(event["epoch"])
    scan = scan_event(event, epoch)
    for site, obs in zip(event["stations"], event["observations"], strict=True):
        record = obs["records"][0]
        if (
            Time(obs["epoch"]) != epoch
            or site["name"] != record["observer"]
            or any(site[k] != obs[k] for k in ("latitude", "longitude", "height"))
        ):
            raise ValueError("Prediction and recording apertures differ")
        times, _ = compare(
            scan, site, epoch, np.ravel(record["dark"]), "DR" * len(record["dark"])
        )
        # Test the numerical round trip independently of observational agreement.
        if not len(times):
            raise ValueError("No crossing available for the native-terrain check")
        track = shadow_track(location(site), epoch + times * u.s, scan.star)
        np.testing.assert_allclose(
            sample_limb(scan.terrain, track).clearance, 0, atol=INTERPOLATION_TOLERANCE
        )


def tunstall():
    event = json.loads((HERE / "tunstall-2019.json").read_text())
    centre = Time("2019-03-26T03:30:27.5")
    scan = scan_event(event, centre, 92.5)
    observation = event["observations"][0]
    video = next(r for r in observation["records"] if r["observer"] == "James Appleton")
    observed = np.ravel(video["dark"]) + (Time(observation["epoch"]) - centre).sec
    for pressure in (0, 1):
        print("Pressure scale", pressure)
        compare(
            replace(scan, pressure_scale=pressure),
            event["stations"][0],
            centre,
            observed,
            "DRDR",
        )


if __name__ == "__main__":
    cases = {"PaintRock": paint_rock, "SouthLeigh": south_leigh, "Tunstall": tunstall}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=cases)
    args = parser.parse_args()
    with (
        iers.conf.set_temp("auto_download", False),
        spice.KernelPool([str(DATA / k) for k in KERNELS]),
    ):
        cases[args.case]()
