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


def event_definition(document):
    """The editable input of an event, station plan or prepared prediction."""
    if isinstance(document, dict) and "inputs" in document:
        inputs = document["inputs"]
        document = inputs.get("event") if isinstance(inputs, dict) else None
    if isinstance(document, dict):
        return document
    raise ValueError("Choose a Limbward event, project or prediction JSON.")


def editable_project(document):
    """Recover the issued array and its time origin from a prepared prediction."""
    event = event_definition(document)
    if "prediction" in event:
        event = {k: v for k, v in event.items() if k != "prediction"}
    if "elevation_sources" in event:
        event = dict(event)
        sources = event.pop("elevation_sources")
        if not isinstance(sources, dict):
            raise ValueError(
                "elevation_sources must map dataset names to source credits."
            )
        sites = []
        for station in event.get("stations", []):
            station = dict(station)
            sample = station.get("mapped_surface") or {}
            label = sample.get("dataset")
            if label in sources and "source" not in sample:
                station["mapped_surface"] = dict(sample, source=sources[label])
                if station.get("height_source") == label:
                    station["height_source"] = sources[label]
            sites.append(station)
        if sites:
            event["stations"] = sites
    if "inputs" not in document or "stations" not in document:
        return event
    fields = (
        "name",
        "latitude",
        "longitude",
        "height",
        "height_source",
        "mapped_surface",
    )
    project = dict(event, timeline_epoch=document["epoch"])
    project["stations"] = [
        {k: s[k] for k in fields if k in s} for s in document["stations"]
    ]
    if document.get("active_station") is None:
        project.pop("active_station", None)
    else:
        project["active_station"] = document["active_station"]
    return project


def contact_indices(station):
    """Original D/R endpoint indices, excluding clipped window boundaries."""
    left, right = station.get("clipped", (False, False))
    return range(int(left), 2 * len(station["dark"]) - int(right))


def station_radial_rates(station):
    """Signed skyline speeds (m/s). Older predictions stored timing response (s/m)."""
    if "radial_rate_m_s" in station:
        return station["radial_rate_m_s"]
    if "limb_response_s_per_m" in station:
        return [
            [-1 / value if value else None for value in pair]
            for pair in station["limb_response_s_per_m"]
        ]
    return None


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

    geometry, sampling = measured.geometry, measured.sampling
    curve = geometry.curve
    dips, gaps = curve.extrema
    comparison = {
        "coarse_step_s": sampling.step,
        "coarse_intervals": sampling.intervals,
    }
    if sampling.max_contact_shift is not None:
        comparison["max_contact_shift_s"] = sampling.max_contact_shift
    record = {
        "window": [curve.time[0] + shift, curve.time[-1] + shift],
        "sampling_sensitive": len(curve.dark) != sampling.intervals,
        "sampling_comparison": comparison,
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
    project = editable_project(campaign)
    if (
        "inputs" not in campaign
        or not campaign.get("stations")
        or not all("dark" in site for site in campaign["stations"])
    ):
        return project
    credits = {}
    for site in project["stations"]:
        sample = site.get("mapped_surface") or {}
        label, source = sample.get("dataset"), sample.get("source")
        if label and source and credits.setdefault(label, source) == source:
            site["mapped_surface"] = {k: v for k, v in sample.items() if k != "source"}
            if site.get("height_source") == source:
                site["height_source"] = label
    if credits:
        project["elevation_sources"] = credits
    result_fields = (
        "offset",
        "closest_ray_height_km",
        "height_above_ground_m",
        "sightline",
        "window",
        "dark",
        "contact_angle_deg",
        "penetration_angle_deg",
        "clearance_angle_deg",
        "clipped",
        "penetration_m",
        "penetration_time",
        "clearance_m",
        "clearance_time",
        "fresnel_s",
        "stellar_contact_modes_s",
        "terrain_contact_errors",
        "terrain_error_warning",
        "sampling_sensitive",
        "sampling_comparison",
    )
    station_results = {}
    for station in campaign["stations"]:
        result = {key: station[key] for key in result_fields if key in station}
        if (rates := station_radial_rates(station)) is not None:
            result["radial_rate_m_s"] = rates
        station_results[station["name"]] = result
    project["prediction"] = {
        "epoch": campaign["epoch"],
        **{
            key: campaign[key] for key in ("ray_model", "provenance") if key in campaign
        },
        "stations": station_results,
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


def load_campaign(path):
    document = json.loads(path.read_bytes())
    plan = event_definition(document)
    sidecar = path.with_suffix(".scouting.json")
    if "scouting" not in plan and sidecar.is_file():
        plan["scouting"] = json.loads(sidecar.read_text(encoding="utf-8"))
    return document
