"""Transfer the sampled skyline to a local, variable-time ground scan."""

import numpy as np
from astropy import units as u
from astropy.coordinates import EarthLocation
from shapely import LineString

from .geometry import ground_point, shadow_track
from .shadow import axis_angle, depth_meridians


def scan_clock(array, stations):
    """Campaign seconds at map centre and ground metres per scan second."""
    nearest = min(
        stations, key=lambda s: np.linalg.norm(array.displacement(s.passage.site))
    )
    reference, shift = nearest.passage, nearest.shift
    scan = reference.scan
    roots = np.concatenate([s.contacts for s in stations])
    if roots.size > 1 and np.ptp(roots) > 0:
        t = reference.curve.time + shift
        inside = (t >= roots.min()) & (t <= roots.max())
        heights = reference.curve.value[inside]
        if heights.size and np.ptp(heights) > 0:
            # At closest approach the time derivative of impact radius is zero.
            instant = reference.centre.reshape(1)
            radii = [
                np.linalg.norm(
                    shadow_track(s, instant, scan.star, scan.pressure_scale).projected
                )
                for s in (
                    reference.site,
                    ground_point(reference.site, array.normal, 1000),
                )
            ]
            scale = radii[1] - radii[0]  # km of ray displacement per ground km
            if scale >= 0.1:
                return (roots.min() + roots.max()) / 2, np.ptp(heights) / (
                    scale * np.ptp(roots)
                )
    return shift, 1000 / scan.half_window


def ground_scan(array, stations, transect, profile, shift):
    """Match skyline angle and projected radius at the map aperture height.

    For each along-track coordinate solve for cross-track position and reception UTC.
    """
    angle = transect.angle
    if not (np.all(np.diff(angle) > 0) or np.all(np.diff(angle) < 0)):
        return None

    midpoint, speed = scan_clock(array, stations)
    along = (profile.time + shift - midpoint) * speed
    normal = array.normal
    origin = EarthLocation.from_geodetic(
        array.origin.lon, array.origin.lat, transect.site.height
    )
    scan = array.scan
    # Simplify in metres before projecting. Keep narrow peaks and both ends.
    vertices = np.asarray(
        LineString(np.column_stack((along, profile.relief)))
        .simplify(0.25, preserve_topology=False)
        .coords
    )
    span, height = vertices.T
    t = np.interp(span, along, profile.time)
    target_angle = np.interp(t, transect.time, angle)
    target_radius = np.interp(t, transect.time, transect.track.radius) + height
    up = np.array(
        [
            np.cos(origin.lat.rad) * np.cos(origin.lon.rad),
            np.cos(origin.lat.rad) * np.sin(origin.lon.rad),
            np.sin(origin.lat.rad),
        ]
    )
    base = ground_point(origin, np.cross(up, normal), span)

    def mismatch(offset, clock_s):
        point = ground_point(base, normal, offset)
        sight = shadow_track(
            point, transect.centre + clock_s * u.s, scan.star, scan.pressure_scale
        )
        difference = axis_angle(*depth_meridians(*sight)) - target_angle
        arc = ((difference + np.pi) % (2 * np.pi) - np.pi) * target_radius
        return np.column_stack((arc, sight.radius - target_radius))

    # Local Jacobian in ground metres and seconds. No additional DEM sampling.
    offset = np.zeros_like(t)
    error = mismatch(offset, t)
    jac = np.stack(
        (mismatch(offset + 1, t) - error, mismatch(offset, t + 1) - error), axis=-1
    )
    if np.any(np.abs(np.linalg.det(jac)) < 1e-6):
        return None
    for _ in range(4):
        step = np.linalg.solve(jac, error[..., None])[..., 0]
        offset -= step[:, 0]
        t -= step[:, 1]
        error = mismatch(offset, t)
        if np.max(np.abs(error)) < 0.25:
            points = ground_point(base, normal, offset)
            return np.column_stack(
                (points.lat.deg.round(7), points.lon.deg.round(7), t.round(3))
            ).tolist()
    return None
