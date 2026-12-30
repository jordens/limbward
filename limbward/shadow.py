"""Evaluate a lunar silhouette along a ray track."""

from dataclasses import dataclass

import numpy as np
import spiceypy as spice

from .geometry import LUNAR_FRAME, RayTrack, unit


def depth_meridians(projected, ray, lunar_epochs):
    """Radial and starward unit vectors of each ray in lunar DEM coordinates."""
    rotation = np.array([spice.pxform("J2000", LUNAR_FRAME, t) for t in lunar_epochs])
    radial = np.einsum("ijk,ik->ij", rotation, unit(projected))
    directions = np.einsum("ijk,ik->ij", rotation, ray)
    return radial, directions


def axis_angle(radial, starward):
    """Unwrapped radians east of projected lunar north along a body-fixed track."""
    east = np.cross([0, 0, 1], starward)
    return np.unwrap(np.arctan2(np.sum(radial * east, axis=1), radial[:, 2]))


def skyline_radii(terrain, radial, directions, radius, *, sides=False, depth_m=None):
    """Projected skyline radii in metres, with optional attaining depths."""
    result = np.empty((len(radial), 2) if sides else len(radial))
    for start in range(0, len(result), 64):
        batch = slice(start, start + 64)
        result[batch] = terrain.radii(
            radial[batch],
            directions[batch],
            sides=sides,
            ray_radius=radius[batch],
            depth_m=None if depth_m is None else depth_m[batch],
        )
    return result


@dataclass(frozen=True)
class LimbSamples:
    """Moon-centred projected radii (m) and body-fixed unit vectors in sample order."""

    ray_radius: np.ndarray
    skyline_radius: np.ndarray
    radial: np.ndarray
    starward: np.ndarray

    @property
    def clearance(self):
        """Signed metres outside the silhouette."""
        return self.ray_radius - self.skyline_radius

    @property
    def angle(self):
        """Unwrapped radians east of projected lunar north."""
        return axis_angle(self.radial, self.starward)


def sample_limb(terrain, track: RayTrack, *, sides=False, depth=None) -> LimbSamples:
    """Evaluate a shadow_track at its supplied epochs, without resampling.

    SPICE positions arrive in km. With sides=True, the skyline columns
    separate negative and positive starward depths. An optional output array
    receives the attaining depths (m), with the same shape as the skyline.
    """
    radial, directions = depth_meridians(*track)
    radius = track.radius
    skyline = skyline_radii(
        terrain, radial, directions, radius, sides=sides, depth_m=depth
    )
    if sides:
        radius = radius[:, None]
    return LimbSamples(radius, skyline, radial, directions)
