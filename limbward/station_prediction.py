"""Topocentric station timelines and contact-scale terrain and diffraction diagnostics."""

from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from astropy import units as u
from astropy.coordinates import EarthLocation
from astropy.time import Time
from rasterio.errors import RasterioIOError

from .astrometry import contact_modes
from .corridor import closest_approach
from .geometry import (
    REFERENCE_KM,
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


@dataclass(frozen=True)
class StationTimeline:
    """Local time and dark intervals in seconds, clearance and starward depth in metres."""

    time: np.ndarray
    clearance: np.ndarray
    depth: np.ndarray
    dark: list[list[float]]
    sampling_comparison: dict

    def visibility(self, shift):
        """Dark intervals and window boundaries on the campaign time axis."""
        return {
            "window": [self.time[0] + shift, self.time[-1] + shift],
            "sampling_sensitive": len(self.dark)
            != self.sampling_comparison["coarse_intervals"],
            "sampling_comparison": self.sampling_comparison,
            "dark": [[a + shift, b + shift] for a, b in self.dark],
            "clipped": [bool(self.clearance[0] < 0), bool(self.clearance[-1] < 0)],
        }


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

    def timeline(self, station, epoch) -> StationTimeline:
        """Sample a fixed window centred on the supplied recording epoch."""
        return station_solution(self, geodetic_coordinates(station), Time(epoch))

    def at_station(self, station, event_epoch, anchor=None) -> "StationPass":
        """Centre on local closest approach. Without a campaign anchor the shift is zero."""
        coords = geodetic_coordinates(station)
        epoch = station_epoch(
            coords, self.star, event_epoch, pressure_scale=self.pressure_scale
        )
        centre = Time(epoch, precision=6)
        return StationPass(
            coords,
            EarthLocation.from_geodetic(*coords),
            centre,
            0.0 if anchor is None else (centre - anchor).to_value(u.s),
            station_solution(self, coords, centre),
        )

    def measurements(self, passage, error_grid, modes, *, height_errors, error_warning):
        """Scientific results for this aperture, with times on the campaign clock."""
        timeline = passage.timeline
        seconds, distance, dark = timeline.time, timeline.clearance, timeline.dark
        rates = contact_radial_rates(seconds, distance, dark)
        peaks, gaps = interval_extrema(seconds, distance, dark)
        result = {
            **timeline.visibility(passage.shift),
            "radial_rate_m_s": rates,
            "penetration_m": (-distance[peaks]).tolist(),
            "penetration_time": (seconds[peaks] + passage.shift).tolist(),
            "clearance_m": distance[gaps].tolist(),
            "clearance_time": (seconds[gaps] + passage.shift).tolist(),
        }
        if dark:
            roots = np.ravel(dark)
            samples = np.concatenate((roots, seconds[peaks], seconds[gaps]))
            track = shadow_track(
                passage.site,
                passage.centre + samples * u.s,
                self.star,
                pressure_scale=self.pressure_scale,
            )
            angles = np.degrees(axis_angle(*depth_meridians(*track))) % 360
            contacts, penetration, clearance_angles = np.split(
                angles, [len(roots), len(roots) + len(peaks)]
            )
            result.update(
                contact_angle_deg=contacts.reshape(-1, 2).tolist(),
                penetration_angle_deg=penetration.tolist(),
                clearance_angle_deg=clearance_angles.tolist(),
            )
        result["fresnel_s"] = fresnel_times(self, passage, rates)
        result["closest_ray_height_km"] = ray_height_at_passage(
            passage.site, passage.centre, self.star, self.pressure_scale
        )
        if error_warning:
            result["terrain_error_warning"] = error_warning
        elif height_errors:
            try:
                result["terrain_contact_errors"] = terrain_contact_errors(self, passage)
            except (RasterioIOError, ValueError) as exc:
                result["terrain_error_warning"] = str(exc)
        if modes is not None:
            result["stellar_contact_modes_s"] = contact_modes(
                seconds, distance, dark, error_grid, *modes
            )
        return result


@dataclass(frozen=True)
class StationPass:
    """Station clearance samples on a local clock centred on closest approach."""

    coords: tuple[float, float, float]
    site: EarthLocation
    centre: Time
    shift: float  # Local time zero in seconds on the campaign clock.
    timeline: StationTimeline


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
    return ray_height_at_passage(site, instant, np.asarray(star), pressure_scale)


def ray_height_at_passage(site, instant, star, pressure_scale):
    projected, _, _ = shadow_track(
        site, instant.reshape(1), star, pressure_scale=pressure_scale
    )
    return float(np.linalg.norm(projected[0]) - REFERENCE_KM)


@lru_cache(maxsize=128)
def station_solution(scan: ContactScan, coords, epoch: Time) -> StationTimeline:
    """Cache by physical aperture, scan and local epoch, independent of the campaign clock."""
    site = EarthLocation.from_geodetic(*coords)
    seconds = np.linspace(
        -scan.half_window, scan.half_window, scan.intervals * scan.subdivisions + 1
    )
    times = epoch + seconds * u.s
    track = shadow_track(site, times, scan.star, pressure_scale=scan.pressure_scale)
    depth = np.empty_like(seconds)
    distance = sample_limb(scan.terrain, track, depth=depth).clearance
    dark = dark_intervals(seconds, distance)
    stride = max(2, scan.subdivisions)
    coarse = np.unique(np.r_[np.arange(0, len(distance), stride), len(distance) - 1])
    coarse_dark = dark_intervals(seconds[coarse], distance[coarse])
    sampling = {
        "coarse_step_s": float(seconds[coarse[1]] - seconds[0]),
        "coarse_intervals": len(coarse_dark),
    }
    if dark and len(dark) == len(coarse_dark):
        sampling["max_contact_shift_s"] = float(
            np.max(np.abs(np.subtract(dark, coarse_dark)))
        )
    return StationTimeline(seconds, distance, depth, dark, sampling)


def terrain_contact_errors(scan, passage):
    """Evaluate the error grid only at unclipped D/R epochs, including ridge changes between samples."""
    timeline = passage.timeline
    time, distance, dark = timeline.time, timeline.clearance, timeline.dark
    roots = np.asarray(dark).ravel()
    indices = np.flatnonzero((roots > time[0]) & (roots < time[-1]))
    estimates = [[None, None] for _ in dark]
    if not len(indices):
        return estimates
    track = shadow_track(
        passage.site,
        passage.centre + roots[indices] * u.s,
        scan.star,
        pressure_scale=scan.pressure_scale,
    )
    heights, projection = scan.terrain.crest_errors(*depth_meridians(*track))
    for i, h, factor in zip(indices, heights, projection, strict=True):
        if np.isfinite(h) and h >= 0:
            pair, edge = divmod(int(i), 2)
            scale = (
                terrain_timing_scale(time, distance, roots[i], h * factor, edge == 0)
                if h
                else 0.0
            )
            estimates[pair][edge] = {"height_m": float(h), "shift_s": scale}
    return estimates


def fresnel_times(scan, passage, rates):
    """Local straight-edge crossing times at 550 nm for isolated, regular contacts."""
    timeline = passage.timeline
    time, distance, dark = timeline.time, timeline.clearance, timeline.dark
    roots = np.ravel(dark)
    result = [[None, None] for _ in dark]
    indices = np.flatnonzero([v is not None for pair in rates for v in pair])
    if not len(indices):
        return result
    instants = passage.centre + roots[indices] * u.s
    p, ray, lunar_epochs = shadow_track(
        passage.site, instants, scan.star, pressure_scale=scan.pressure_scale
    )
    radial, direction = depth_meridians(p, ray, lunar_epochs)
    tangent = np.cross(direction, radial)
    receive = ephemeris_time(instants)
    length = fresnel_length(receive - lunar_epochs)
    delta = (length / (1000 * np.linalg.norm(p, axis=1)))[:, None]
    # Sample both sides of the limb on the optical length scale.
    try:
        edges = [
            scan.terrain.radii(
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
