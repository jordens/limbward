"""Software and reference data used to produce an issued prediction."""

import hashlib
import json
import platform
import sys
from datetime import UTC, datetime
from functools import cache
from importlib.metadata import version
from pathlib import Path

import rasterio
import spiceypy as spice

from .fetch import FILES
from .geometry import LUNAR_FRAME, RAY_MODEL, geodetic_coordinates
from .identity import generator, revision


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


def replay_fingerprint(event, stations, epoch, model):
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


def bind_prediction(campaign, event, terrain):
    """Record the adopted inputs and their replay checks in a fresh prediction."""
    inputs = dict(
        event,
        terrain_sha256=terrain.checksums,
        terrain_error_sha256=campaign["terrain_error_sha256"],
        iers_data_version=version("astropy-iers-data"),
    )
    # The report's resolved station records and clock own these values.
    for key in ("station_count", "stations", "active_station", "timeline_epoch"):
        inputs.pop(key, None)
    campaign["event"] = inputs
    provenance = campaign["provenance"]
    provenance["projection_sha256"] = projection_fingerprint(inputs)
    provenance["replay_sha256"] = replay_fingerprint(
        inputs, campaign["stations"], campaign["epoch"], campaign["ray_model"]
    )
    return inputs


def verify_prediction(event, issued):
    """Require the same physical inputs and numerical software to redraw issued results."""
    anchor = event["timeline_epoch"]
    provenance = issued["provenance"]
    if (
        issued["ray_model"] != RAY_MODEL
        # A commit can change git describe without changing the source digest.
        or dict(provenance["software"], limbward_revision=None)
        != dict(prediction_software(), limbward_revision=None)
        or provenance.get("projection_sha256") != projection_fingerprint(event)
        or provenance.get("replay_sha256")
        != replay_fingerprint(event, event["stations"], anchor, issued["ray_model"])
    ):
        raise ValueError(
            "Recalculate the project to draw station details with these inputs."
        )


def prediction_provenance(terrain, astronomy, *, stellar_epoch_utc, used_height_errors):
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
    }
    if terrain.parent_url:
        result["lunar_dem_parent"] = terrain.parent_url
    if used_height_errors:
        result["lunar_error_file"] = terrain.error_path.name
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
