"""Sample the predicted skyline at observed contact epochs."""

import numpy as np
from astropy import units as u
from astropy.time import Time

from .geometry import REFERENCE_KM, location, shadow_track
from .shadow import sample_limb


def observed_profile(site, star, terrain, step, pressure_scale, reference_angle=None):
    """Sample one aperture, returning None when no contact times are supplied.

    All records index one time axis in seconds from the site's UTC epoch.
    Include the observed instants and both limits of each timing tolerance so
    the sampled clearance range uses the whole window. The optional reference
    angle selects the turn of the unwrapped lunar axis angle in degrees.
    """
    records = [r for r in site["records"] if r.get("dark") or r.get("observed_s")]
    if not records:
        return None
    instants = []
    samples = []
    for record in records:
        contacts = np.ravel(record.get("observed_s", record.get("dark")))
        tolerance = np.broadcast_to(record.get("time_accuracy_s", 0), contacts.shape)
        if not np.all(np.isfinite(tolerance)) or np.any(tolerance < 0):
            raise ValueError(
                "Observation time accuracy must be nonnegative finite seconds."
            )
        samples.append((record, contacts, tolerance))
        instants.append(contacts)
        if tolerance.any():
            instants.extend(
                contacts + fraction * tolerance for fraction in np.linspace(-1, 1, 9)
            )
    knots = np.concatenate(instants)
    seconds = np.union1d(knots, np.arange(knots.min(), knots.max(), step))
    times = Time(site["epoch"]) + seconds * u.s
    track = shadow_track(location(site), times, star, pressure_scale=pressure_scale)
    limb = sample_limb(terrain, track)
    angle = np.degrees(limb.angle)
    angle -= 360 * np.floor(angle[0] / 360)
    if reference_angle is not None:
        angle += 360 * round((reference_angle - angle[0]) / 360)
    sphere = 1000 * REFERENCE_KM
    reports = []
    clearance = limb.clearance
    for record, contacts, tolerance in samples:
        indices = np.searchsorted(seconds, contacts)
        reports.append(
            {
                "observer": record["observer"],
                **({"method": record["method"]} if record.get("method") else {}),
                "indices": indices.tolist(),
                "ray_minus_skyline_m": clearance[indices].tolist(),
                **{
                    key: record[key]
                    for key in ("kinds", "observed_minus_calculated_s")
                    if key in record
                },
            }
        )
        if tolerance.any():
            ranges = []
            for t, dt in zip(contacts, tolerance, strict=True):
                left, right = np.searchsorted(seconds, [t - dt, t + dt])
                window = clearance[left : right + 1]
                ranges.append([float(window.min()), float(window.max())])
            reports[-1].update(
                time_accuracy_s=record["time_accuracy_s"], clearance_range_m=ranges
            )
    return {
        "site": {key: site[key] for key in ("latitude", "longitude", "height")},
        "angle_deg": angle.tolist(),
        "epoch": site["epoch"],
        "seconds": seconds.tolist(),
        "edge_m": (limb.skyline_radius - sphere).tolist(),
        "ray_m": (limb.ray_radius - sphere).tolist(),
        "records": reports,
    }


def observed_profiles(observations, star, terrain, step, pressure_scale=1.0):
    profiles = []
    for site in observations:
        angle = profiles[0]["angle_deg"][0] if profiles else None
        profile = observed_profile(site, star, terrain, step, pressure_scale, angle)
        if profile is not None:
            profiles.append(profile)
    return profiles
