"""Topocentric station timelines and contact-scale terrain and diffraction diagnostics."""

from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from astropy import units as u
from astropy.coordinates import EarthLocation
from astropy.time import Time
from rasterio.errors import RasterioIOError

from .astrometry import contact_modes
from .geometry import (
    REFERENCE_KM,
    closest_approach,
    ephemeris_time,
    fresnel_length,
    geodetic_coordinates,
    shadow_track,
    visible_pointing,
)
from .shadow import (
    axis_angle,
    contact_radial_rates,
    dark_intervals,
    depth_meridians,
    interval_extrema,
    sample_limb,
    terrain_timing_scale,
)
from .terrain import LolaTerrain, OutsideLunarWindow
from .transect import Transect, transect_geometry


@dataclass(frozen=True)
class StationTimeline:
    """Local time and dark intervals in seconds, clearance and starward depth in metres."""

    time: np.ndarray
    clearance: np.ndarray
    depth: np.ndarray
    dark: list[list[float]]
    coarse_step: float
    coarse_intervals: int
    max_contact_shift: float | None

    @classmethod
    def from_samples(cls, time, clearance, depth, subdivisions):
        """Find intervals and compare with the coarser grid, keeping both window ends."""
        dark = dark_intervals(time, clearance)
        stride = max(2, subdivisions)
        coarse = np.unique(np.r_[np.arange(0, len(time), stride), len(time) - 1])
        coarse_dark = dark_intervals(time[coarse], clearance[coarse])
        shift = None
        if dark and len(dark) == len(coarse_dark):
            shift = float(np.max(np.abs(np.subtract(dark, coarse_dark))))
        step = time[coarse[1]] - time[0]
        return cls(time, clearance, depth, dark, step, len(coarse_dark), shift)

    @property
    def clipped(self):
        """Whether the first and last endpoints are window limits instead of D/R."""
        return bool(self.clearance[0] < 0), bool(self.clearance[-1] < 0)


@dataclass(frozen=True)
class Extrema:
    """Samples at local times (s), signed ray minus skyline (m) and axis angles (rad)."""

    time: np.ndarray
    clearance: np.ndarray
    angle: np.ndarray


@dataclass(frozen=True)
class TerrainError:
    """Crest height RMS (m) and timing scale (s), or the limiting turn or window."""

    height: float
    shift: float | str


@dataclass(frozen=True)
class StationMeasurements:
    """Local measurements in SI. Endpoint pairs follow the timeline, including clipped ends."""

    timeline: StationTimeline
    closest_ray_height: float
    contact_angle: np.ndarray
    dips: Extrema
    gaps: Extrema
    radial_rates: list[list[float | None]]
    fresnel: list[list[float | None]]
    terrain_errors: list[list[TerrainError | None]] | None
    terrain_warning: str | None
    stellar_modes: list[list[np.ndarray | None]] | None


@dataclass(frozen=True)
class ContactScan:
    """Evaluate apertures with one propagated star, terrain model and time grid.

    Station mappings give longitude and latitude in degrees and ellipsoidal
    height in metres. The caller supplies the active ephemeris kernel pool.
    """

    terrain: LolaTerrain
    star: tuple[float, ...]
    half_window: float
    intervals: int
    subdivisions: int
    pressure_scale: float = 1.0

    def __post_init__(self):
        # Equivalent scans share timelines across planner requests.
        object.__setattr__(self, "star", tuple(self.star))

    @classmethod
    def from_sampling(cls, terrain, star, sampling, pressure_scale=1.0):
        half = sampling["half_window"]
        step = sampling["step"]
        intervals = int(np.ceil(2 * half / step))
        subdivisions = max(1, int(np.ceil(step / sampling["station_step"])))
        return cls(terrain, star, half, intervals, subdivisions, pressure_scale)

    def time_grid(self, *, fine=False):
        """Local seconds including both limits, with aligned coarse and fine grids."""
        intervals = self.intervals * self.subdivisions if fine else self.intervals
        return np.linspace(-self.half_window, self.half_window, intervals + 1)

    def transect(self, site, axis, centre) -> Transect:
        """Project the coarse scan along a terrestrial unit vector at the aperture."""
        return transect_geometry(
            site, axis, centre, self.time_grid(), self.star, self.pressure_scale
        )

    def timeline(self, station, epoch) -> StationTimeline:
        """Sample a fixed window centred on the supplied recording epoch."""
        return station_solution(self, geodetic_coordinates(station), Time(epoch))

    def at_station(self, station, event_epoch) -> "StationPass":
        """Centre the scan on local closest approach near the supplied event epoch."""
        coords = geodetic_coordinates(station)
        epoch = station_epoch(
            coords, self.star, event_epoch, pressure_scale=self.pressure_scale
        )
        centre = Time(epoch, precision=6)
        return StationPass(
            self,
            coords,
            EarthLocation.from_geodetic(*coords),
            centre,
            station_solution(self, coords, centre),
        )


@dataclass(frozen=True)
class StationPass:
    """Station clearance samples on a local clock centred on closest approach."""

    scan: ContactScan
    coords: tuple[float, float, float]
    site: EarthLocation
    centre: Time
    timeline: StationTimeline

    def measurements(self, *, stellar=None, height_errors=False) -> StationMeasurements:
        """Measure on the local clock. Optional stellar modes are (time grid, delay, height)."""
        timeline = self.timeline
        time, distance, dark = timeline.time, timeline.clearance, timeline.dark
        rates = contact_radial_rates(time, distance, dark)
        peaks, gaps = interval_extrema(time, distance, dark)
        roots = np.ravel(dark)
        # One ray evaluation serves contact directions, extrema and closest approach.
        samples = np.concatenate((roots, time[peaks], time[gaps], [0.0]))
        instants = self.centre + samples * u.s
        track = shadow_track(
            self.site, instants, self.scan.star, self.scan.pressure_scale
        )
        radial, starward = depth_meridians(*track)
        angles = axis_angle(radial, starward)
        contacts, dips, clear = np.split(
            angles[:-1], [roots.size, roots.size + peaks.size]
        )
        endpoints = slice(roots.size)
        geometry = _ContactGeometry(
            roots,
            radial[endpoints],
            starward[endpoints],
            track.radius[endpoints],
            ephemeris_time(instants[endpoints]) - track.lunar_epochs[endpoints],
        )
        height = np.linalg.norm(track.projected[-1]) - REFERENCE_KM
        errors = warning = None
        if height_errors:
            try:
                errors = terrain_contact_errors(self.scan.terrain, timeline, geometry)
            except (RasterioIOError, ValueError) as exc:
                warning = str(exc)
        return StationMeasurements(
            timeline=timeline,
            closest_ray_height=height * 1000,
            contact_angle=contacts.reshape(-1, 2),
            dips=Extrema(time[peaks], distance[peaks], dips),
            gaps=Extrema(time[gaps], distance[gaps], clear),
            radial_rates=rates,
            fresnel=fresnel_times(self.scan.terrain, timeline, geometry, rates),
            terrain_errors=errors,
            terrain_warning=warning,
            stellar_modes=contact_modes(time, distance, dark, *stellar)
            if stellar is not None
            else None,
        )


@dataclass(frozen=True)
class _ContactGeometry:
    """Local times (s), body-fixed meridians, impact radii (m) and light times (s)."""

    time: np.ndarray
    radial: np.ndarray
    starward: np.ndarray
    radius: np.ndarray
    light_time: np.ndarray


@lru_cache(maxsize=128)
def station_epoch(coords, star, epoch, pressure_scale=1.0):
    site = EarthLocation.from_geodetic(*coords)
    centre = closest_approach(
        site, Time(epoch), np.asarray(star), pressure_scale=pressure_scale
    )
    visible_pointing(site, centre, np.asarray(star))
    centre.precision = 6
    return centre.utc.isot


def closest_ray_height(coords, star, epoch, pressure_scale):
    """Signed ray height in km above the lunar sphere at this aperture's closest approach."""
    instant = Time(station_epoch(coords, star, epoch, pressure_scale=pressure_scale))
    site = EarthLocation.from_geodetic(*coords)
    track = shadow_track(
        site, instant.reshape(1), np.asarray(star), pressure_scale=pressure_scale
    )
    return float(np.linalg.norm(track.projected[0]) - REFERENCE_KM)


@lru_cache(maxsize=128)
def station_solution(scan: ContactScan, coords, epoch: Time) -> StationTimeline:
    """Cache by physical aperture, scan and local epoch, independent of the campaign clock."""
    site = EarthLocation.from_geodetic(*coords)
    seconds = scan.time_grid(fine=True)
    times = epoch + seconds * u.s
    track = shadow_track(site, times, scan.star, pressure_scale=scan.pressure_scale)
    depth = np.empty_like(seconds)
    distance = sample_limb(scan.terrain, track, depth=depth).clearance
    return StationTimeline.from_samples(seconds, distance, depth, scan.subdivisions)


def terrain_contact_errors(terrain, timeline, geometry):
    """Evaluate the error grid only at unclipped D/R epochs, including ridge changes between samples."""
    time, distance, dark = timeline.time, timeline.clearance, timeline.dark
    roots = geometry.time
    indices = np.flatnonzero((roots > time[0]) & (roots < time[-1]))
    estimates = [[None, None] for _ in dark]
    if not len(indices):
        return estimates
    if terrain.error_path is None:
        raise ValueError("This lunar terrain has no height-error grid.")
    heights, projection = terrain.crest_errors(
        geometry.radial[indices], geometry.starward[indices]
    )
    for i, h, factor in zip(indices, heights, projection, strict=True):
        if np.isfinite(h) and h >= 0:
            pair, edge = divmod(int(i), 2)
            scale = (
                terrain_timing_scale(time, distance, roots[i], h * factor, edge == 0)
                if h
                else 0.0
            )
            estimates[pair][edge] = TerrainError(float(h), scale)
    return estimates


def fresnel_times(terrain, timeline, geometry, rates):
    """Local straight-edge crossing times at 550 nm for isolated, regular contacts."""
    time, distance, dark = timeline.time, timeline.clearance, timeline.dark
    roots = geometry.time
    result = [[None, None] for _ in dark]
    indices = np.flatnonzero([v is not None for pair in rates for v in pair])
    if not len(indices):
        return result
    radial, direction = geometry.radial[indices], geometry.starward[indices]
    tangent = np.cross(direction, radial)
    length = fresnel_length(geometry.light_time[indices])
    delta = (length / geometry.radius[indices])[:, None]
    # Sample both sides of the limb on the optical length scale.
    try:
        edges = [
            terrain.radii(
                np.cos(k * delta) * radial + np.sin(k * delta) * tangent, direction
            )
            for k in (-1, 0, 1)
        ]
    except OutsideLunarWindow:
        return result
    gradients = np.diff(edges, axis=0) / length
    for j, i in enumerate(indices):
        a, b = divmod(int(i), 2)
        rate = -rates[a][b]  # Rate of clearance, positive when the star emerges.
        tau = length[j] * np.hypot(1, gradients[:, j].mean()) / abs(rate)
        root = roots[i]
        left, right = root - tau, root + tau
        if left <= (roots[i - 1] if i else time[0]) or right >= (
            roots[i + 1] if i + 1 < len(roots) else time[-1]
        ):
            continue
        # Withhold the estimate at a turn, sharp corner or changing crossing speed.
        if abs(np.diff(np.arctan(gradients[:, j]))[0]) > np.radians(15):
            continue
        predicted = np.array([-tau, tau]) * rate
        actual = np.interp([left, right], time, distance)
        if np.all(abs(actual - predicted) <= 0.25 * abs(predicted)):
            result[a][b] = float(tau)
    return result
