"""Software and reference data used to produce an issued prediction."""

import hashlib
import json
import platform
import sys
from contextlib import contextmanager
from datetime import UTC, datetime
from functools import cache
from importlib.metadata import version
from pathlib import Path

import numpy as np
import rasterio
import spiceypy as spice
from astropy.utils import iers

from .clearance import INTERPOLATION_TOLERANCE, RAY_ALLOWANCE, SKYLINE_TOLERANCE
from .fetch import FILES, KERNELS, verify_astronomy
from .geometry import LUNAR_FRAME, RAY_MODEL, geodetic_coordinates
from .identity import generator, revision
from .orientation import orientation_rows, saved_orientation


def astrometric_state(star):
    """Canonical catalogue inputs to stellar propagation, in replay digest order."""
    astrometry = (
        "epoch_year",
        "ra_deg",
        "dec_deg",
        "pm_ra_cosdec_mas_yr",
        "pm_dec_mas_yr",
        "parallax_mas",
        "rv_km_s",
    )
    # Browser JSON can spell the same measurement as an integer or signed zero.
    return [float(star.get(k) or 0) + 0.0 for k in astrometry]


def replay_fingerprint(event, stations, epoch, model, orientation):
    """Identify the physical inputs and clocks used for a station sequence."""
    inputs = {
        "model": model,
        "event_epoch": event["epoch"],
        "clock": epoch,
        "star": astrometric_state(event["star"]),
        "pressure": [
            float(event["pressure_reading"][k]) + 0.0 for k in ("hpa", "height")
        ]
        if "pressure_reading" in event
        else None,
        "sampling": {k: float(v) for k, v in event["sampling"].items()},
        "astronomy": event["astronomy_sha256"],
        "orientation": orientation,
        "terrain": event["terrain_sha256"],
        "stations": {
            s["name"]: [float(value) + 0.0 for value in geodetic_coordinates(s)]
            for s in stations
        },
    }
    return _fingerprint(inputs)


def projection_fingerprint(event):
    """Additional inputs to issued offsets and uncertainties, independent of ray replay."""
    origin = event.get("array_reference", event["reference"])
    star = event["star"]
    return _fingerprint(
        {
            "origin": [float(x) + 0.0 for x in geodetic_coordinates(origin)],
            "terrain_error": event.get("terrain_error_sha256"),
            "errors": [float(x) + 0.0 for x in star.get("astrometry_errors", ())],
            "correlations": [
                float(x) + 0.0 for x in star.get("astrometry_correlations", ())
            ],
        }
    )


def _fingerprint(inputs):
    encoded = json.dumps(inputs, sort_keys=True, allow_nan=False)
    return hashlib.sha256(encoded.encode()).hexdigest()


def timeline_fingerprint(epoch, stations):
    """Bind the issued clock, coverage and crossings across browser JSON round trips."""
    return _fingerprint(
        [
            epoch,
            {
                name: [
                    [float(t) + 0.0 for t in s["window"]],
                    [[float(a) + 0.0, float(b) + 0.0] for a, b in s["dark"]],
                    float(s["closest_ray_height_km"]) + 0.0,
                    s["clipped"],
                ]
                for name, s in stations.items()
            },
        ]
    )


def verify_timeline(epoch, issued):
    expected = issued["provenance"].get("timeline_sha256")
    if not expected:
        raise ValueError(
            "This project has no timeline checksum. Open the saved times in Limbward or choose Recalculate to issue a new prediction."
        )
    if expected != timeline_fingerprint(epoch, issued["stations"]):
        raise ValueError(
            "Cannot verify the saved station times. Download the original project from the field sheet or recalculate from the event."
        )


def check_passage(name, saved, curve, shift):
    """Require the same crossings and coverage within half a displayed millisecond."""
    if (
        list(curve.clipped) != saved["clipped"]
        or len(curve.dark) != len(saved["dark"])
        or not np.allclose(
            curve.time[[0, -1]] + shift, saved["window"], rtol=0, atol=0.0005
        )
        or not np.allclose(
            curve.endpoints + shift, np.ravel(saved["dark"]), rtol=0, atol=0.0005
        )
    ):
        raise ValueError(
            f"Station {name}: the solver does not reproduce the saved timeline. Recalculate for a new comparison."
        )


def bind_prediction(campaign, event, terrain):
    """Record the adopted inputs and their replay checks in a fresh prediction."""
    inputs = dict(
        event,
        terrain_sha256=terrain.checksums,
        terrain_error_sha256=campaign["terrain_error_sha256"],
    )
    # The report's resolved station records and clock own these values.
    for key in ("station_count", "stations", "active_station", "timeline_epoch"):
        inputs.pop(key, None)
    campaign["event"] = inputs
    provenance = campaign["provenance"]
    inputs.setdefault("iers_data_version", version("astropy-iers-data"))
    provenance["orientation"] = orientation_rows(event["epoch"])
    provenance["timeline_sha256"] = timeline_fingerprint(
        campaign["epoch"], {s["name"]: s for s in campaign["stations"]}
    )
    provenance["projection_sha256"] = projection_fingerprint(inputs)
    provenance["replay_sha256"] = replay_fingerprint(
        inputs,
        campaign["stations"],
        campaign["epoch"],
        campaign["ray_model"],
        provenance["orientation"],
    )
    return inputs


def verify_inputs(event, issued):
    """Check the issued inputs without requiring local data or a matching solver."""
    provenance = issued.get("provenance", {})
    binding = provenance.get("replay_sha256")
    if not binding or not provenance.get("orientation"):
        raise ValueError(
            "This prediction predates replay with saved Earth orientation. "
            "Open it in Limbward and choose Recalculate to make a new comparison."
        )
    if not event.get("astronomy_sha256") or not event.get("terrain_sha256"):
        raise ValueError(
            "The project lacks the issued input hashes. Use Download project on the original field sheet."
        )
    if binding != replay_fingerprint(
        event,
        event["stations"],
        event["timeline_epoch"],
        issued.get("ray_model"),
        provenance["orientation"],
    ):
        raise ValueError(
            "The project inputs differ from the issued prediction. "
            "Use Download project on the original field sheet for the issued inputs."
        )
    return provenance["orientation"]


def verify_replay(event, issued):
    """Check inputs shared by station views, numerical replay and reduction."""
    model = issued.get("ray_model")
    if model != RAY_MODEL:
        raise ValueError(
            f"Cannot replay issued ray model {model!r}. Open the project and choose Recalculate."
        )
    orientation = verify_inputs(event, issued)
    verify_timeline(event["timeline_epoch"], issued)
    return orientation


@contextmanager
def replay_astronomy(project, installed):
    """Use a verified project's own IERS samples only for this calculation."""
    if "prediction" not in project:
        verify_astronomy(project, installed)
        yield installed
        return
    rows = verify_replay(project, project["prediction"])
    saved = project["astronomy_sha256"]
    for name in KERNELS:
        if installed[name] != saved[name]:
            raise ValueError(
                f"The issued {name} is unavailable. Open the project and choose Recalculate for a new comparison."
            )
    with iers.earth_orientation_table.set(saved_orientation(rows)):
        yield saved


def verify_prediction(event, issued):
    """Station views also depend on the ground origin and uncertainty inputs."""
    if issued["provenance"].get("projection_sha256") != projection_fingerprint(event):
        raise ValueError("Recalculate to draw station details with these inputs.")
    verify_replay(event, issued)


def prediction_provenance(terrain, astronomy, *, stellar_epoch_utc, height_errors):
    hashes = {**astronomy, **terrain.checksums}
    sources = {}
    for url, checksum in FILES.items():
        name = Path(url).name
        if hashes.get(name) == checksum:
            sources[name] = url
    result = {
        "generator": generator(),
        "computed_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "software": prediction_software(),
        "reference_files": sources,
        "stellar_propagation_epoch_utc": stellar_epoch_utc,
        "lunar_frame": LUNAR_FRAME,
        "numerical_allowances": {
            "ray": RAY_ALLOWANCE,
            "skyline": SKYLINE_TOLERANCE,
            "interpolation": INTERPOLATION_TOLERANCE,
        },
    }
    if terrain.parent_url:
        result["lunar_dem_parent"] = terrain.parent_url
    if height_errors:
        result["lunar_error_file"] = height_errors.name
    return result


@cache
def prediction_software():
    """Identify the running numerical stack without recording local paths."""
    packages = (
        "limbward",
        "astropy",
        "numpy",
        "scipy",
        "spiceypy",
        "pyerfa",
        "rasterio",
    )
    software = {
        "limbward_revision": revision(),
        "python": platform.python_version(),
        "cspice": spice.tkvrsn("TOOLKIT"),
        "gdal": rasterio.__gdal_version__,
        **{p: version(p) for p in packages},
    }
    if getattr(sys, "frozen", False):
        with Path(sys.executable).open("rb") as binary:
            software["executable_sha256"] = hashlib.file_digest(
                binary, "sha256"
            ).hexdigest()
    else:
        digest = hashlib.sha256()
        for module in sorted(Path(__file__).parent.glob("*.py")):
            digest.update(
                module.name.encode()
                + b"\0"
                + hashlib.sha256(module.read_bytes()).digest()
            )
        software["python_sources_sha256"] = digest.hexdigest()
    return software
