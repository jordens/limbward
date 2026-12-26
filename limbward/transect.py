"""Project the lunar skyline onto a ground transect and find placement bands."""

from dataclasses import dataclass
from itertools import pairwise

import numpy as np
from astropy import units as u
from astropy.coordinates import EarthLocation
from astropy.time import Time

from .geometry import RayTrack, ground_point, shadow_track, unit
from .shadow import axis_angle, depth_meridians, sample_limb


@dataclass(frozen=True)
class GroundProfile:
    """Local time and delay (s), skyline above the ray, depth and ground offset (m)."""

    time: np.ndarray
    relief: np.ndarray
    depth: np.ndarray | None
    offset: np.ndarray
    delay: np.ndarray


@dataclass(frozen=True)
class Transect:
    """Projection at local times (s) and unwrapped lunar angles (rad).

    Scale is radial displacement per metre along the ground axis. The delay
    gradient (s/m) follows the same lunar meridian where the scan is invertible.
    """

    site: EarthLocation
    centre: Time
    axis: np.ndarray
    time: np.ndarray
    track: RayTrack
    angle: np.ndarray
    scale: np.ndarray
    delay_gradient: np.ndarray

    def profile(self, terrain, *, with_depth=False) -> GroundProfile:
        """Sample the scan grid, optionally locating the crest for the field sheet."""
        depth = np.empty_like(self.time, dtype=float) if with_depth else None
        samples = sample_limb(terrain, self.track, depth=depth)
        return self.project(self.time, samples.clearance, depth)

    def project(self, time, clearance, depth=None) -> GroundProfile:
        """Project ray minus skyline (m) at local times (s) within this transect."""
        scale = np.interp(time, self.time, self.scale)
        gradient = np.interp(time, self.time, self.delay_gradient)
        relief = -clearance
        offset = relief / scale
        return GroundProfile(time, relief, depth, offset, offset * gradient)


def transect_geometry(site, axis, centre, seconds, star, pressure_scale) -> Transect:
    """Compare two rays 1 km apart. SPICE positions are in km, so scale is km/km."""
    times = centre + seconds * u.s
    track = shadow_track(site, times, star, pressure_scale=pressure_scale)
    across = shadow_track(
        ground_point(site, axis, 1000), times, star, pressure_scale=pressure_scale
    )
    projected = track.projected
    scale = np.sum((across.projected - projected) * unit(projected), axis=1)
    if np.min(scale) < 0.1:
        raise ValueError("transect projection is ill-conditioned")
    angle = axis_angle(*depth_meridians(*track))
    angle_step = axis_angle(*depth_meridians(*across)) - angle
    angle_step = (angle_step + np.pi) % (2 * np.pi) - np.pi
    # Follow the same lunar meridian as the observer moves one kilometre.
    # At a reversing scan the angle has no single local inverse over the window.
    delay = np.zeros_like(scale)
    if np.all(np.diff(angle) > 0) or np.all(np.diff(angle) < 0):
        time_shift = -angle_step / np.gradient(angle, seconds)
        radial_speed = np.gradient(np.linalg.norm(projected, axis=1), seconds)
        matched_scale = scale + radial_speed * time_shift
        if np.all(matched_scale >= 0.1):
            scale = matched_scale
            delay = time_shift / 1000
    return Transect(site, centre, axis, seconds, track, angle, scale, delay)


def crossing_bands(profile):
    """Runs of constant crossing count. Boundaries may have a tangent contact."""
    levels, index = np.unique(profile, return_inverse=True)
    if levels.size < 2:
        return []
    changes = np.zeros(levels.size, dtype=int)
    low = np.minimum(index[:-1], index[1:])
    high = np.maximum(index[:-1], index[1:])
    np.add.at(changes, low, 1)
    np.add.at(changes, high, -1)
    crossings = changes.cumsum()[:-1]
    edges = np.r_[0, np.flatnonzero(np.diff(crossings)) + 1, len(crossings)]
    return [(levels[a], levels[b], int(crossings[a])) for a, b in pairwise(edges)]


def interesting_span(profile, minimum=None):
    """Widest connected band with four or more nominal crossings."""
    counts = crossing_bands(profile)
    if not counts:
        raise ValueError("flat profile; specify array centre and spacing")
    available = max(count for _, _, count in counts)
    if minimum is not None and not 1 <= minimum <= available:
        raise ValueError(
            f"requested contact threshold unavailable; maximum here is {available}"
        )
    threshold = min(4, available) if minimum is None else minimum
    bands = []
    for low, high, count in counts:
        if count >= threshold:
            if bands and bands[-1][1] == low:
                bands[-1][1] = high
            else:
                bands.append([low, high])
    low, high = max(bands, key=lambda band: (band[1] - band[0], -abs(sum(band))))
    return low, high, threshold
