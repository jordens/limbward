"""Translate between event inputs, campaign records and portable predictions."""

import json
import math
from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    from .station_prediction import StationMeasurements


def station_code(index):
    """Alphabetic instrument code for the supported 64-site array."""
    prefix, letter = divmod(index, 26)
    return (chr(64 + prefix) if prefix else "") + chr(65 + letter)


def project_json(document):
    """UTF-8 JSON shared by project saves and batch reports."""
    return (
        json.dumps(document, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    ).encode()


def validate_project(project):
    """Check the shared project fields and bind each result to one aperture."""
    if not isinstance(project, dict):
        raise TypeError("Expected a Limbward project.")
    fields = {"title": str, "epoch": str, "reference": dict, "star": dict}
    invalid = [
        key for key, kind in fields.items() if not isinstance(project.get(key), kind)
    ]
    if invalid:
        raise ValueError(
            "Missing Limbward project fields or wrong type: " + ", ".join(invalid)
        )
    if "prediction" in project:
        if not project.get("timeline_epoch"):
            raise ValueError("Missing timeline_epoch for the predicted contacts.")
        names = [s["name"] for s in project.get("stations", [])]
        prediction = project["prediction"]
        results = prediction.get("stations") if isinstance(prediction, dict) else None
        if (
            not names
            or not isinstance(results, dict)
            or len(names) != len(results)
            or set(names) != results.keys()
        ):
            raise ValueError("Prediction results must match the station names.")
        from .provenance import verify_inputs, verify_timeline

        provenance = prediction.get("provenance", {})
        if "replay_sha256" in provenance:
            verify_inputs(project, prediction)
        if "timeline_sha256" in provenance:
            verify_timeline(project["timeline_epoch"], prediction)


def read_project(data):
    """Read project JSON or extract the project from a full batch report."""
    project = json.loads(data)
    if isinstance(project, dict) and "event" in project:
        project = issued_project(project)
    validate_project(project)
    return project


def editable_project(project, *, terrain=None, recalculate=False):
    """Return inputs for a new calculation, expanding shared elevation credits.

    Keep the installed file requirements unless recalculating with current
    astronomy. The terrain stays pinned unless explicitly overridden.
    Nested data can be shared with the issued project, so replace changed
    records instead of mutating them.
    """
    if not isinstance(project, dict):
        raise TypeError("Expected a Limbward project.")
    event = project.copy()
    event.pop("prediction", None)
    if recalculate:
        event.pop("astronomy_sha256", None)
        event.pop("iers_data_version", None)
    if terrain is not None:
        event["terrain"] = terrain
        event.pop("terrain_sha256", None)
        event.pop("terrain_error_sha256", None)
    sources = event.pop("elevation_sources", {})
    if not isinstance(sources, dict):
        raise TypeError("elevation_sources must map dataset names to source credits.")
    if not sources:
        return event
    event["stations"] = [dict(site) for site in project["stations"]]
    for station in event["stations"]:
        sample = station.get("mapped_surface") or {}
        label = sample.get("dataset")
        if label in sources and "source" not in sample:
            station["mapped_surface"] = dict(sample, source=sources[label])
            if station.get("height_source") == label:
                station["height_source"] = sources[label]
    return event


def calculation_inputs(path, *, terrain, recalculate):
    """Return editable inputs and the source of the Earth orientation for this run."""
    project = read_project(path.read_bytes())
    event = editable_project(project, terrain=terrain, recalculate=recalculate)
    return event, event if recalculate else project


def numerical_warnings(name, station, budget):
    """Report search coverage and crossing accuracy separately on the issued clock."""
    if duration := station["sampling_comparison"]["unresolved"]:
        yield f"At {name}, the rate check or subdivision limit left {1000 * duration:.3g} ms unresolved."
    residuals = (
        abs(c) for pair in station["contact_clearance"] for c in pair if c is not None
    )
    worst = max(residuals, default=0)
    limit = budget["interpolation"]
    if worst > limit:
        yield f"At {name}, the largest absolute contact clearance was {worst:.4g} m (limit {limit:g} m)."


def contact_indices(station):
    """Original D/R endpoint indices, excluding clipped window boundaries."""
    left, right = station.get("clipped", (False, False))
    return range(int(left), 2 * len(station["dark"]) - int(right))


def stellar_cut(modes, shift):
    """Encode the stellar uncertainty band on the campaign clock."""
    return {
        "time": (modes.time + shift).tolist(),
        "sigma_m": np.linalg.norm(modes.height, axis=1).tolist(),
        "max_along_seconds": float(np.linalg.norm(modes.delay, axis=1).max()),
    }


def measurement_record(measured: "StationMeasurements", shift):
    """Encode local measurements on the campaign clock using the existing project units."""

    # Campaign records pair D/R endpoints and use skyline rise, opposite to clearance.
    def pairs(values):
        return [list(values[i : i + 2]) for i in range(0, len(values), 2)]

    geometry = measured.geometry
    curve = geometry.curve
    dips, gaps = curve.extrema
    record = {
        "window": [curve.time[0] + shift, curve.time[-1] + shift],
        "sampling_comparison": measured.sampling,
        "contact_clearance": pairs(measured.contact_clearance),
        "dark": [[a + shift, b + shift] for a, b in curve.dark],
        "clipped": list(curve.clipped),
        "radial_rate_m_s": pairs([-r if r is not None else None for r in curve.rates]),
        "penetration_m": (-curve.value[dips]).tolist(),
        "penetration_time": (curve.time[dips] + shift).tolist(),
        "clearance_m": curve.value[gaps].tolist(),
        "clearance_time": (curve.time[gaps] + shift).tolist(),
        "fresnel_s": pairs(measured.fresnel),
        "closest_ray_height_km": geometry.closest_ray_height / 1000,
    }
    if curve.dark:
        record.update(
            contact_angle_deg=pairs(
                (np.degrees(geometry.contact_angle) % 360).tolist()
            ),
            penetration_angle_deg=(np.degrees(geometry.dip_angle) % 360).tolist(),
            clearance_angle_deg=(np.degrees(geometry.gap_angle) % 360).tolist(),
        )
    if measured.terrain_warning:
        record["terrain_error_warning"] = measured.terrain_warning
    if measured.terrain_errors is not None:
        record["terrain_contact_errors"] = pairs(
            [
                {"height_m": error.height, "shift_s": error.shift} if error else None
                for error in measured.terrain_errors
            ]
        )
    if measured.stellar_modes is not None:
        record["stellar_contact_modes_s"] = pairs(
            [v.tolist() if v is not None else None for v in measured.stellar_modes]
        )
    return record


def issued_project(campaign):
    """Portable inputs and the last computed station sequences, without figure data."""
    project = dict(campaign["event"], timeline_epoch=campaign["epoch"])
    if campaign.get("active_station") is not None:
        project["active_station"] = campaign["active_station"]
    apertures = []
    results = {}
    credits = {}
    for station in campaign["stations"]:
        result = station.copy()
        site = {
            key: result.pop(key)
            for key in (
                "name",
                "latitude",
                "longitude",
                "height",
                "height_source",
                "mapped_surface",
            )
            if key in result
        }
        apertures.append(site)
        results[site["name"]] = result
        sample = site.get("mapped_surface") or {}
        label, source = sample.get("dataset"), sample.get("source")
        if label and source and credits.setdefault(label, source) == source:
            site["mapped_surface"] = {k: v for k, v in sample.items() if k != "source"}
            if site.get("height_source") == source:
                site["height_source"] = label
    if credits:
        project["elevation_sources"] = credits
    project["stations"] = apertures
    project["prediction"] = {
        "ray_model": campaign["ray_model"],
        "provenance": campaign["provenance"],
        "stations": results,
    }
    return project


def sampling_settings(event, **overrides):
    settings = {"step": 0.25, "station_step": 0.05, "half_window": 150}
    for key, default in settings.items():
        settings[key] = event.get("sampling", {}).get(key, default)
        if overrides.get(key) is not None:
            settings[key] = overrides[key]
    if not all(math.isfinite(v) and v > 0 for v in settings.values()) or (
        settings["step"] > settings["half_window"]
    ):
        raise ValueError(
            "use positive finite sample spacings within the observing window"
        )
    return settings
