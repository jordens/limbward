"""Regional smooth grazing limit with UTC ticks and sampled deployment bands."""

import numpy as np
from astropy import units as u
from astropy.coordinates import EarthLocation

from .geometry import (
    REFERENCE_KM,
    ground_point,
    ground_transect,
    shadow_track,
    unit,
    visible_pointing,
)
from .transect import interesting_span, transect_geometry


def closest_approach(site, epoch, star, pressure_scale=1.0):
    """Interpolate the minimum projected radius inside the search window."""
    search = np.arange(-1800, 1801, 10)
    projected, _, _ = shadow_track(
        site, epoch + search * u.s, star, pressure_scale=pressure_scale
    )
    radii = np.linalg.norm(projected, axis=1)
    index = np.argmin(radii)
    if index in (0, len(search) - 1):
        raise ValueError(
            "Closest approach at this position falls outside the 30-minute search "
            "on either side of the event time. Check the UTC date, latitude and longitude."
        )
    before, minimum, after = radii[index - 1 : index + 2]
    correction = 5 * (before - after) / (before - 2 * minimum + after)
    return epoch + (search[index] + correction) * u.s


def mean_limit(site, epoch, star, pressure_scale=1.0):
    """Move a nearby terrestrial seed onto the tangent track of the mean sphere."""
    for _ in range(5):
        centre = closest_approach(site, epoch, star, pressure_scale=pressure_scale)
        instant = centre.reshape(1)
        axis = ground_transect(site, instant, star, pressure_scale=pressure_scale)
        track, _, _ = shadow_track(site, instant, star, pressure_scale=pressure_scale)
        radius = np.linalg.norm(track[0])
        residual = REFERENCE_KM - radius
        if abs(residual) < 0.0001:
            return site, centre, axis
        test, _, _ = shadow_track(
            ground_point(site, axis, 1000), instant, star, pressure_scale=pressure_scale
        )
        derivative = np.linalg.norm(test[0]) - radius
        if derivative < 0.1 or abs(residual / derivative) > 200:
            raise ValueError(
                "choose a reference site closer to the visible graze corridor"
            )
        site = ground_point(site, axis, 1000 * residual / derivative)
    raise ValueError("could not locate the mean limit near the supplied reference")


def smooth_track(site, times, star, pressure_scale=1.0):
    """At each reception time solve |p| = R and p·(dp/dt) = 0 for lon/lat."""

    def residual(lon, lat):
        trial = EarthLocation.from_geodetic(lon * u.deg, lat * u.deg, site.height)
        p, _, _ = shadow_track(trial, times, star, pressure_scale=pressure_scale)
        # A four-second chord suppresses epoch roundoff in the tangent direction.
        plus, _, _ = shadow_track(
            trial, times + 2 * u.s, star, pressure_scale=pressure_scale
        )
        minus, _, _ = shadow_track(
            trial, times - 2 * u.s, star, pressure_scale=pressure_scale
        )
        return np.column_stack(
            (
                np.linalg.norm(p, axis=1) - REFERENCE_KM,
                np.sum(p * unit(plus - minus), axis=1),
            )
        )

    lon = np.full(times.size, site.lon.deg)
    lat = np.full(times.size, site.lat.deg)
    for _ in range(8):
        error = residual(lon, lat)
        if np.max(abs(error)) < 0.001:
            return EarthLocation.from_geodetic(lon * u.deg, lat * u.deg, site.height)
        step = 0.001
        jacobian = (
            np.stack(
                (residual(lon + step, lat) - error, residual(lon, lat + step) - error),
                axis=-1,
            )
            / step
        )
        delta = np.linalg.solve(jacobian, error[..., None])[..., 0]
        lon -= delta[:, 0]
        lat -= delta[:, 1]
    raise ValueError("regional track could not be located near the event reference")


def planning_corridor(
    site,
    centre,
    star,
    terrain,
    half_window,
    step,
    track_seconds=None,
    pressure_scale=1.0,
):
    """Suggested multi-contact band sampled along the local observing window."""
    # Resolve track curvature for road-scale viewing independently of the
    # more expensive terrain sections. Each sixth of the track has both ends.
    span = half_window if track_seconds is None else track_seconds
    per_section = max(1, int(np.ceil(span / 6)))
    offsets = np.linspace(-span, span, 6 * per_section + 1)
    times = centre + offsets * u.s
    track = smooth_track(site, times, star, pressure_scale=pressure_scale)
    visible_pointing(track, times, star)
    seconds = np.linspace(
        -half_window, half_window, int(np.ceil(2 * half_window / step)) + 1
    )
    bands = []
    for point, epoch in zip(track[::per_section], times[::per_section], strict=True):
        axis = ground_transect(
            point, epoch.reshape(1), star, pressure_scale=pressure_scale
        )
        transect = transect_geometry(point, axis, epoch, seconds, star, pressure_scale)
        bands.append(interesting_span(transect.profile(terrain).offset))
    xyz = track.get_itrs().cartesian.xyz.to_value(u.km).T
    lon, lat = track.lon.rad, track.lat.rad
    up = np.column_stack(
        (np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat))
    )
    normal = unit(np.cross(up, np.gradient(xyz, axis=0)))
    if normal[-1] @ axis < 0:
        normal *= -1
    low, high = [
        ground_point(track, normal, np.interp(offsets, offsets[::per_section], widths))
        for widths in np.array(bands).T[:2]
    ]
    nodes = [
        {
            "centre": [p.lat.deg, p.lon.deg],
            "low": [a.lat.deg, a.lon.deg],
            "high": [b.lat.deg, b.lon.deg],
            "epoch": t.utc.isot + "Z",
        }
        for p, a, b, t in zip(track, low, high, times, strict=True)
    ]
    return {
        "nodes": nodes,
        "length_km": float(np.linalg.norm(np.diff(xyz, axis=0), axis=1).sum()),
        "minimum_crossings": int(np.min(np.array(bands)[:, 2])),
    }
