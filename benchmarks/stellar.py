"""Propagate the benchmark catalogue uncertainties without loading lunar terrain."""

import argparse
import json
from pathlib import Path

import numpy as np
import spiceypy as spice
from astropy.time import Time
from astropy.utils import iers
from japan import STARS, instruments
from sequence import Recording

from limbward.astrometry import CatalogueErrors
from limbward.campaign import sampling_settings
from limbward.fetch import KERNELS, default_data_directory
from limbward.geometry import location, propagated_star
from limbward.predict import orientation_scales


def report(label, catalogue, epoch, windows):
    star = propagated_star(catalogue, epoch)
    errors = CatalogueErrors.from_catalogue(catalogue, epoch)
    heights = []
    orientation = []
    for site, centre, half in windows:
        aperture = location(site)
        scales = orientation_scales(centre, aperture)
        orientation.append([scales["ut1_site_error_m"], *scales["pole_site_errors_m"]])
        modes = errors.project(aperture, centre, star, half)
        if modes is None:
            raise ValueError(f"{label}: no monotone cut at {site['name']}")
        heights.extend(np.linalg.norm(modes.height, axis=1))
    print(
        label,
        catalogue["source"],
        f"{errors.years:+.2f} yr, ray height σ {max(heights):.3g} m",
    )
    print(
        "  Site displacement from daily UT1, pole x, pole y errors (mm)",
        np.round(1000 * np.max(orientation, axis=0), 2),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=default_data_directory())
    parser.add_argument(
        "--geoid", type=Path, default=Path("/usr/share/proj/egm96_15.gtx")
    )
    args = parser.parse_args()
    with (
        iers.conf.set_temp("auto_download", False),
        spice.KernelPool([str(args.data / k) for k in KERNELS]),
    ):
        for path in sorted(Path(__file__).parent.glob("*-20??.json")):
            event = json.loads(path.read_text())
            epoch = Time(event["epoch"])
            half = sampling_settings(event)["half_window"]
            report(
                path.stem,
                event["star"],
                epoch,
                [(site, epoch, half) for site in event["stations"]],
            )
        for target, catalogue in STARS.items():
            stations = list(
                instruments(target, args.geoid, args.data / "Latest_Observations.zip")
            )
            windows = []
            for site, rows in stations:
                recording = Recording(rows)
                windows.append((site, recording.centre, recording.half))
            report(target, catalogue, Time(stations[0][1][0]["Obs"]), windows)
