"""Topocentric station timelines and contact-scale terrain and diffraction diagnostics."""

from dataclasses import dataclass
from functools import cached_property, lru_cache

import numpy as np
from astropy import units as u
from astropy.coordinates import EarthLocation
from astropy.time import Time
from rasterio.errors import RasterioIOError

from .astrometry import StellarModes
from .clearance import Clearance, refine
from .geometry import (
    REFERENCE_KM,
    closest_approach,
    ephemeris_time,
    fresnel_length,
    geodetic_coordinates,
    shadow_track,
    visible_pointing,
)
from .shadow import axis_angle, depth_meridians, sample_limb
from .terrain import LolaTerrain, OutsideLunarWindow
from .transect import Transect, transect_geometry


@dataclass(frozen=True)
class TerrainError:
    """Crest height RMS (m) and timing scale (s), or the limiting turn or window."""

    height: float
    shift: float | str


@dataclass(frozen=True)
class ContactGeometry:
    """Lunar angles (rad) and body-fixed endpoint geometry (m, s) in curve order."""

    curve: Clearance
    closest_ray_height: float
    contact_angle: np.ndarray
    dip_angle: np.ndarray
    gap_angle: np.ndarray
    radial: np.ndarray
    starward: np.ndarray
    radius: np.ndarray
    light_time: np.ndarray


@dataclass(frozen=True)
class StationMeasurements:
    """Local measurements in SI. Endpoint arrays include clipped ends in curve order."""

    geometry: ContactGeometry
    sampling: dict[str, float | None]
    contact_clearance: list[float | None]
    fresnel: list[float | None]
    terrain_errors: list[TerrainError | None] | None
    terrain_warning: str | None
    stellar_modes: list[np.ndarray | None] | None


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

    @cached_property
    def grid(self):
        """Local seconds including both limits, with aligned coarse and fine grids."""
        return np.linspace(
            -self.half_window, self.half_window, self.intervals * self.subdivisions + 1
        )

    @property
    def display_times(self):
        return self.grid[:: self.subdivisions]

    def transect(self, site, axis, centre) -> Transect:
        """Project the coarse scan along a terrestrial unit vector at the aperture."""
        return transect_geometry(
            site, axis, centre, self.display_times, self.star, self.pressure_scale
        )

    def _sample(self, site, centre):
        def evaluate(seconds):
            track = shadow_track(
                site, centre + seconds * u.s, self.star, self.pressure_scale
            )
            depth = np.empty_like(seconds)
            limb = sample_limb(self.terrain, track, depth=depth)
            return limb, depth

        seconds = self.grid
        visible_pointing(site, centre + seconds[[0, -1]] * u.s, self.star)
        limb, depth = evaluate(seconds)
        widths = np.diff(seconds)
        # Secant speed plus half a step of acceleration (see geometry reference).
        margin = 10 * widths.max() / 2
        speed = np.max(abs(np.diff(limb.ray_radius)) / widths) + margin
        rotation = (
            sum(
                np.max(np.linalg.norm(np.diff(axis, axis=0), axis=1) / widths)
                for axis in (limb.radial, limb.starward)
            )
            + margin / self.terrain.outer_radius
        )
        slope = self.terrain.slope_bound(
            limb.radial, limb.starward, rotation * widths.max() / 2
        )
        rate = float(speed + rotation * slope)

        def extra(times):
            samples, depths = evaluate(times)
            return samples.clearance, depths

        curve, depth, unresolved = refine(seconds, limb.clearance, depth, rate, extra)
        sampling = curve.compare_sampling(seconds)
        sampling.update(rate_limit=rate, unresolved=unresolved)
        return curve, depth, sampling

    def timeline(self, station, epoch) -> "StationPass":
        """Return the curve and its sampling checks on the supplied recording clock."""
        return station_solution(self, geodetic_coordinates(station), epoch)

    def at_station(self, station, event_epoch) -> "StationPass":
        """Centre the scan on local closest approach near the supplied event epoch."""
        coords = geodetic_coordinates(station)
        epoch = station_epoch(
            coords, self.star, event_epoch, pressure_scale=self.pressure_scale
        )
        return station_solution(self, coords, epoch)


@dataclass(frozen=True)
class StationPass:
    """Station clearance samples on a local clock centred on closest approach."""

    scan: ContactScan
    coords: tuple[float, float, float]
    site: EarthLocation
    centre: Time
    curve: Clearance
    depth: np.ndarray
    sampling: dict[str, float | None]

    @cached_property
    def geometry(self) -> ContactGeometry:
        """Evaluate directions at all endpoints and extrema in one ray calculation."""
        curve = self.curve
        peaks, gaps = curve.extrema
        roots = curve.endpoints
        # One ray evaluation serves contact directions, extrema and closest approach.
        samples = np.concatenate((roots, curve.time[peaks], curve.time[gaps], [0.0]))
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
        height = np.linalg.norm(track.projected[-1]) - REFERENCE_KM
        return ContactGeometry(
            curve=curve,
            closest_ray_height=height * 1000,
            contact_angle=contacts,
            dip_angle=dips,
            gap_angle=clear,
            radial=radial[endpoints],
            starward=starward[endpoints],
            radius=track.radius[endpoints],
            light_time=ephemeris_time(instants[endpoints])
            - track.lunar_epochs[endpoints],
        )

    def measurements(
        self, *, stellar: StellarModes | None = None, height_errors=None
    ) -> StationMeasurements:
        """Measure on the local clock with optional stellar and terrain uncertainties."""
        curve, geometry = self.curve, self.geometry
        errors = warning = None
        if height_errors:
            try:
                errors = terrain_contact_errors(
                    self.scan.terrain, geometry, height_errors
                )
            except (RasterioIOError, ValueError) as exc:
                warning = str(exc)
        clearance, fresnel = contact_diagnostics(self.scan.terrain, geometry)
        return StationMeasurements(
            geometry=geometry,
            sampling=self.sampling,
            contact_clearance=clearance,
            fresnel=fresnel,
            terrain_errors=errors,
            terrain_warning=warning,
            stellar_modes=stellar.contact_shifts(curve)
            if stellar is not None
            else None,
        )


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
def station_solution(scan: ContactScan, coords, epoch) -> StationPass:
    """Cache by physical aperture, scan and local epoch, independent of the campaign clock."""
    site = EarthLocation.from_geodetic(*coords)
    centre = Time(epoch, precision=6)
    return StationPass(scan, coords, site, centre, *scan._sample(site, centre))


def terrain_contact_errors(terrain, geometry: ContactGeometry, path):
    """Evaluate the error grid only at unclipped D/R epochs, including ridge changes between samples."""
    curve = geometry.curve
    indices = curve.contacts
    estimates = [None] * curve.endpoints.size
    if not indices:
        return estimates
    if path not in terrain.error_paths:
        raise ValueError("This lunar terrain has no height-error grid.")
    heights, projection = terrain.crest_errors(
        path,
        geometry.radial[indices],
        geometry.starward[indices],
        geometry.radius[indices],
    )
    for i, h, factor in zip(indices, heights, projection, strict=True):
        if np.isfinite(h) and h >= 0:
            scale = curve.timing_scale(i, h * factor) if h else 0.0
            estimates[i] = TerrainError(float(h), scale)
    return estimates


def contact_diagnostics(terrain, geometry: ContactGeometry):
    """Recheck clearance at interpolated UTCs and estimate straight-edge times."""
    curve = geometry.curve
    result = [None] * curve.endpoints.size
    clearance = result.copy()
    indices = list(curve.contacts)
    if not indices:
        return clearance, result
    radial, direction = geometry.radial[indices], geometry.starward[indices]
    tangent = np.cross(direction, radial)
    length = fresnel_length(geometry.light_time[indices])
    delta = (length / geometry.radius[indices])[:, None]
    # Sample both sides of the limb on the optical length scale.
    centre = terrain.radii(radial, direction, ray_radius=geometry.radius[indices])
    for i, residual in zip(indices, geometry.radius[indices] - centre, strict=True):
        clearance[i] = float(residual)
    try:
        edges = [
            centre
            if k == 0
            else terrain.radii(
                np.cos(k * delta) * radial + np.sin(k * delta) * tangent, direction
            )
            for k in (-1, 0, 1)
        ]
    except OutsideLunarWindow:
        return clearance, result
    gradients = np.diff(edges, axis=0) / length
    for j, i in enumerate(indices):
        rate = curve.rates[i]
        if rate is None:
            continue
        tau = length[j] * np.hypot(1, gradients[:, j].mean()) / abs(rate)
        # Withhold the estimate at a turn, sharp corner or changing crossing speed.
        if abs(np.diff(np.arctan(gradients[:, j]))[0]) > np.radians(15):
            continue
        if curve.linear_crossing(i, tau):
            result[i] = float(tau)
    return clearance, result
