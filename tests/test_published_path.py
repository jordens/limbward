"""Internal ray geometry and reference calculations."""

import json
import unittest
from pathlib import Path

import erfa
import numpy as np
import spiceypy as spice
from astropy import units as u
from astropy.coordinates import EarthLocation
from astropy.time import Time
from astropy.utils import iers

from benchmarks.spica import path_samples, transverse_errors
from limbward.clearance import RAY_ALLOWANCE
from limbward.corridor import mean_limit
from limbward.fetch import KERNELS, default_data_directory
from limbward.geometry import (
    atmospheric_offset,
    ground_point,
    location,
    observing_circumstances,
    propagated_star,
    shadow_track,
    unit,
)
from limbward.shadow import axis_angle, depth_meridians
from limbward.transect import transect_geometry

DATA = default_data_directory()


@unittest.skipUnless(
    all((DATA / k).is_file() for k in KERNELS), "requires SPICE kernels"
)
class RayGeometry(unittest.TestCase):
    def test_transect_transports_a_lunar_meridian(self):
        event = json.loads(Path("events/berlin.json").read_text())
        epoch = Time(event["epoch"])
        star = propagated_star(event["star"], epoch)
        seconds = np.arange(-120, 121, 2)
        offset = -2000
        with (
            iers.conf.set_temp("auto_download", False),
            spice.KernelPool([str(DATA / k) for k in KERNELS]),
        ):
            site, centre, axis = mean_limit(location(event["reference"]), epoch, star)
            transect = transect_geometry(site, axis, centre, seconds, star, 1)
            times = centre + (seconds + offset * transect.delay_gradient) * u.s
            displaced = shadow_track(ground_point(site, axis, offset), times, star)
            angle_change = axis_angle(*depth_meridians(*displaced)) - transect.angle
        radius = transect.track.radius
        np.testing.assert_allclose(angle_change * radius, 0, atol=2)
        # A skyline at the displaced ray must project back to that observer.
        profile = transect.project(seconds, radius - displaced.radius)
        np.testing.assert_allclose(profile.offset, offset, atol=2)

    def test_solar_chord_against_finite_distance_deflection(self):
        event = json.loads(Path("events/berlin.json").read_text())
        times = Time([event["epoch"]])
        site = location(event["reference"])
        star = propagated_star(event["star"], times[0])
        et = (times.tdb - Time("J2000", scale="tdb")).to_value(u.s)
        with (
            iers.conf.set_temp("auto_download", False),
            spice.KernelPool([str(DATA / k) for k in KERNELS]),
        ):
            track = shadow_track(site, times, star)
            passage = track.lunar_epochs
            info = observing_circumstances(site, times[0], star, event["star"])
            earth, _ = spice.spkpos("EARTH", et, "J2000", "NONE", "SSB")
            sun, _ = spice.spkpos("SUN", et, "J2000", "NONE", "SSB")
            moon, _ = spice.spkpos("MOON", passage, "J2000", "NONE", "SSB")
            moon_now, _ = spice.spkpos("MOON", et, "J2000", "NONE", "SSB")
            station = site.get_gcrs_posvel(times)[0]
            observer = earth + station.xyz.to_value(u.km).T
            state, _ = spice.spkezr("MOON", passage, "J2000", "NONE", "SSB")
            beta = state[:, 3:] / spice.clight()
            along = np.sum(track.starward * beta, axis=1)
            speed = along + np.sqrt(1 - np.sum(beta**2, axis=1) + along**2)
            ray = speed[:, None] * track.starward - beta
            raised = EarthLocation.from_geodetic(
                site.lon, site.lat, site.height + 1 * u.km
            )
            up = unit((raised.get_gcrs_posvel(times)[0] - station).xyz.to_value(u.km).T)
            air = atmospheric_offset(site, up, ray)
            projected = observer - moon + air
            projected -= np.sum(projected * ray, axis=1)[:, None] * ray
            # At either end of the depth search, compare with the Moon's
            # ephemeris evaluated at the photon's own passage epoch.
            for depth in (-200, 200):
                distance = np.linalg.norm(observer - moon) + depth
                centre, _ = spice.spkpos(
                    "MOON", et - distance / spice.clight(), "J2000", "NONE", "SSB"
                )
                point = observer - centre + distance * ray + air
                np.testing.assert_allclose(
                    np.cross(point - track.projected, track.starward), 0, atol=1e-5
                )
        p = unit(star - observer)
        from_sun = observer - sun
        e = unit(from_sun)
        au = np.linalg.norm(from_sun, axis=1) / u.au.to(u.km)
        length = np.sum((moon - observer) * p, axis=1)
        # A fictitious source on the chord at lunar range and the distant
        # star share the short leg. Subtract their local angular deflections.
        q = unit(from_sun + length[:, None] * p)
        expected = unit(p + (erfa.ldsun(p, e, au) - erfa.ld(1.0, p, q, e, au, 1e-6)))
        self.assertLess(float(np.linalg.norm(expected - ray) * length.item()), 2e-6)

        # Reconstruct the uncorrected catalogue intercept in the adopted plane
        # directly from the ephemeris and compare to the summed field-sheet terms.
        n = unit(projected[0])
        axes = np.array([n, np.cross(ray[0], n)])
        shifts = info["ray_shifts_m"]
        ra, dec = np.radians([event["star"]["ra_deg"], event["star"]["dec_deg"]])
        catalogue = np.array(
            [np.cos(ra) * np.cos(dec), np.sin(ra) * np.cos(dec), np.sin(dec)]
        )
        separation = (observer - moon)[0]
        straight = separation - catalogue * (separation @ ray[0]) / (catalogue @ ray[0])
        np.testing.assert_allclose(
            sum(
                np.array(shifts[k])
                for k in ("space_motion", "parallax", "solar_bending", "atmosphere")
            ),
            1000 * (axes @ (projected[0] - straight)),
            atol=1e-3,
        )
        np.testing.assert_allclose(
            shifts["lunar_centre"], 1000 * (axes @ (moon_now - moon)[0]), atol=1e-3
        )
        self.assertLess(np.dot(shifts["solar_bending"], axes @ (sun - observer)[0]), 0)

    def test_transverse_ray_allowance(self):
        # Western horizon, middle of the path and eastern end.
        _, sites, times, star = path_samples([0, 36, -1])
        with (
            iers.conf.set_temp("auto_download", False),
            spice.KernelPool([str(DATA / k) for k in KERNELS]),
        ):
            for errors in transverse_errors(sites, times, star):
                self.assertLess(errors.max(), RAY_ALLOWANCE)
