"""Place local station passages in a shared terrestrial, lunar and time frame."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from functools import cached_property

import numpy as np
from astropy import units as u
from astropy.time import Time
from astropy.utils import iers

from .astrometry import CatalogueErrors, StellarModes
from .corridor import mean_limit
from .geometry import (
    ground_transect,
    location,
    pressure_ratio,
    propagated_star,
    shadow_track,
    unit,
)
from .provenance import check_passage
from .shadow import depth_meridians
from .station_prediction import ContactScan, StationPass


def earth_orientation(epoch):
    _, status = epoch.get_delta_ut1_utc(return_status=True)
    if status < 0:
        raise ValueError("event is outside Earth-orientation table coverage")
    return {
        iers.FROM_IERS_B: "final",
        iers.FROM_IERS_A: "rapid",
        iers.FROM_IERS_A_PREDICTION: "forecast",
    }[int(status)]


def nearest_utc_minute(instant):
    """Choose the nearer civil minute boundary, including across a leap second."""
    utc = instant.utc.ymdhms
    minute = datetime(utc.year, utc.month, utc.day, utc.hour, utc.minute, tzinfo=UTC)
    start, end = Time([minute, minute + timedelta(minutes=1)])
    length = round((end - start).sec)
    return start if utc.second < length / 2 else end


@dataclass(frozen=True)
class Station:
    """An aperture and its passage with campaign clock shift (s) and ground offset (m)."""

    passage: StationPass
    shift: float
    offset: float
    modes: StellarModes | None

    @property
    def contacts(self):
        """Unclipped contact times on the campaign clock."""
        curve = self.passage.curve
        return curve.endpoints[curve.contacts] + self.shift

    def profile(self):
        """Project the solved clearance on this aperture's local ground axis."""
        passage = self.passage
        scan = passage.scan
        axis = ground_transect(
            passage.site,
            passage.centre.reshape(1),
            scan.star,
            pressure_scale=scan.pressure_scale,
        )
        transect = scan.transect(passage.site, axis, passage.centre)
        curve = passage.curve
        return transect, transect.project(curve.time, curve.value, passage.depth)


class CampaignFrame:
    """Shared campaign frame, uncertainty inputs and aperture measurements."""

    def __init__(self, event, terrain, *, baseline=None):
        self.baseline = baseline
        self.event = event
        pressure_scale = pressure_ratio(event)
        epoch = Time(event["epoch"])
        # Reject an out-of-range search before solving the limit.
        earth_orientation(epoch)
        star = propagated_star(event["star"], epoch)
        seed = location(event.get("array_reference", event["reference"]))
        # Standard air fixes the campaign axes across edits to measured pressure.
        origin, origin_time, normal = mean_limit(seed, epoch, star)
        anchor = (
            Time(event["timeline_epoch"])
            if event.get("timeline_epoch")
            else nearest_utc_minute(origin_time)
        )
        anchor.precision = 6
        self.epoch, self.anchor = epoch, anchor
        self.origin, self.origin_time, self.normal = origin, origin_time, normal
        self.origin_xyz = origin.itrs.cartesian.xyz.to_value(u.m)
        self.scan = ContactScan.from_sampling(
            terrain, star, event["sampling"], pressure_scale
        )

    @cached_property
    def catalogue_errors(self):
        return CatalogueErrors.from_catalogue(self.event["star"], self.epoch)

    @cached_property
    def basis(self):
        """Orient the lunar tangent along the scan at the campaign origin."""
        times = self.origin_time + np.arange(-1, 2) * u.s
        radial, rays = depth_meridians(
            *shadow_track(self.origin, times, self.scan.star)
        )
        tangent = unit(np.cross(rays[1], radial[1]))
        if (radial[2] - radial[0]) @ tangent < 0:
            tangent = -tangent
        return np.stack((radial[1], tangent, rays[1]))

    @cached_property
    def placement_axis(self):
        """Use measured air for placement while the campaign origin stays fixed."""
        site, centre, axis = self.origin, self.origin_time, self.normal
        if self.scan.pressure_scale != 1:
            seed = location(self.event.get("array_reference", self.event["reference"]))
            site, centre, axis = mean_limit(
                seed,
                self.epoch,
                self.scan.star,
                pressure_scale=self.scan.pressure_scale,
            )
        return site, axis, centre

    @cached_property
    def mean_transect(self):
        return self.scan.transect(*self.placement_axis)

    @cached_property
    def mean_profile(self):
        return self.mean_transect.profile(self.scan.terrain, with_depth=True)

    def displacement(self, site):
        """ITRS displacement from the campaign origin in metres."""
        return site.itrs.cartesian.xyz.to_value(u.m) - self.origin_xyz

    def stellar_modes(self, point, instant):
        if self.catalogue_errors is None:
            return None
        return self.catalogue_errors.project(
            point,
            instant,
            self.scan.star,
            self.scan.half_window,
            pressure_scale=self.scan.pressure_scale,
        )

    def at_station(self, aperture, *, stellar=False):
        """Solve an aperture on the campaign clock, optionally projecting catalogue errors."""
        passage = self.scan.at_station(aperture, self.event["epoch"])
        shift = (passage.centre - self.anchor).to_value(u.s)
        if self.baseline is not None:
            name = aperture["name"]
            check_passage(name, self.baseline["stations"][name], passage.curve, shift)
        offset = self.displacement(passage.site) @ self.normal
        modes = self.stellar_modes(passage.site, passage.centre) if stellar else None
        return Station(passage, shift, offset, modes)
