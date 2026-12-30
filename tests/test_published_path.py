"""Sky geometry along Occult's published 2024 Spica southern limit."""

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
from scipy.integrate import quad_vec

from limbward.clearance import RAY_ALLOWANCE
from limbward.corridor import mean_limit
from limbward.fetch import KERNELS, default_data_directory
from limbward.geometry import (
    LUNAR_FRAME,
    atmospheric_offset,
    ground_point,
    location,
    observing_circumstances,
    propagated_star,
    shadow_track,
    target_pointing,
    unit,
)
from limbward.shadow import axis_angle, depth_meridians
from limbward.transect import transect_geometry

DATA = default_data_directory()


def transverse_errors(sites, times, star):
    """Distance in metres from independently traced photons to the frozen body-frame line."""
    track = shadow_track(sites, times, star)
    et = (times.tdb - Time("J2000", scale="tdb")).to_value(u.s)

    def position(body, epoch):
        return spice.spkpos(body, epoch, "J2000", "NONE", "SSB")[0]

    def rotate(epoch, points):
        matrices = [spice.pxform("J2000", LUNAR_FRAME, t) for t in epoch]
        return np.einsum("ijk,ik->ij", matrices, points)

    station = sites.get_gcrs_posvel(times)[0]
    observer = position("EARTH", et) + station.xyz.to_value(u.km).T
    distance = np.linalg.norm(position("MOON", et) - observer, axis=1)
    for _ in range(5):
        moon = position("MOON", et - distance / spice.clight())
        distance = np.linalg.norm(moon - observer, axis=1)

    # Subtract the finite-source deflection on the short leg, as in the
    # solar chord test. Integrate first-order bending along the vacuum path.
    p = unit(star - observer)
    sun = observer - position("SUN", et)
    e = unit(sun)
    au = np.linalg.norm(sun, axis=1) / u.au.to(u.km)
    q = unit(sun + distance[:, None] * p)
    ray = unit(p + (erfa.ldsun(p, e, au) - erfa.ld(1.0, p, q, e, au, 1e-6)))
    raised = EarthLocation.from_geodetic(sites.lon, sites.lat, sites.height + 1 * u.km)
    up = unit((raised.get_gcrs_posvel(times)[0] - station).xyz.to_value(u.km).T)
    mu = (ray * up).sum(axis=1)
    radius = 6371000 / 8400

    def moment(s):
        r = np.sqrt(radius**2 + 2 * radius * s * mu + s**2)
        return s * np.exp(radius - r) * radius / r

    column = 0.0023 * np.exp(-sites.height.to_value(u.m) / 8400)
    air = (column * quad_vec(moment, 0, np.inf)[0])[:, None] * (up - mu[:, None] * ray)
    origin = rotate(track.lunar_epochs, track.projected)
    axis = rotate(track.lunar_epochs, track.starward)
    for depth in (-200, 0, 200):
        length = distance + depth
        passage = et - length / spice.clight()
        point = observer - position("MOON", passage) + length[:, None] * ray + air
        yield 1000 * np.linalg.norm(
            np.cross(rotate(passage, point) - origin, axis), axis=1
        )


@unittest.skipUnless(
    all((DATA / k).is_file() for k in KERNELS), "requires SPICE kernels"
)
class SpicaPath(unittest.TestCase):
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

    def test_published_solar_cusps(self):
        star = json.loads(Path("benchmarks/spica-2024.json").read_text())["star"]
        rows = [
            ("10:53:49", -107, 33 + 25 / 60 + 32.5 / 3600, 13.08, "S"),
            ("11:17:09", -89.5, 65 + 42 / 60 + 26.4 / 3600, -12.35, "N"),
        ]
        with (
            iers.conf.set_temp("auto_download", False),
            spice.KernelPool([str(DATA / k) for k in KERNELS]),
        ):
            for clock, lon, lat, angle, cusp in rows:
                instant = Time("2024-11-27T" + clock)
                site = location({"latitude": lat, "longitude": lon, "height": 0})
                info = observing_circumstances(
                    site, instant, propagated_star(star, instant), star
                )
                self.assertEqual(info["solar_cusp_angle"]["cusp"], cusp)
                self.assertAlmostEqual(
                    info["solar_cusp_angle"]["degrees"], angle, delta=0.05
                )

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

    def test_published_limit(self):
        event = json.loads(Path("benchmarks/spica-2024.json").read_text())
        path = np.genfromtxt(
            "benchmarks/spica-occult-path.csv",
            delimiter=",",
            names=True,
            dtype=None,
            encoding="utf-8",
        )
        sites = EarthLocation.from_geodetic(
            path["longitude_deg"] * u.deg,
            path["latitude_deg"] * u.deg,
            path["ellipsoidal_height_m"] * u.m,
        )
        times = Time(path["utc"])
        star = propagated_star(event["star"], Time(event["epoch"]))
        with (
            iers.conf.set_temp("auto_download", False),
            spice.KernelPool([str(DATA / k) for k in KERNELS]),
        ):
            radii = []
            for seconds in (-5, 0, 5):
                projected, _, _ = shadow_track(sites, times + seconds * u.s, star)
                radii.append(np.linalg.norm(projected, axis=1))
            pointing = target_pointing(sites, times, star)
            for errors in transverse_errors(sites, times, star):
                self.assertLess(errors.max(), RAY_ALLOWANCE)
        before, centre, after = radii
        minimum_seconds = 2.5 * (before - after) / (before - 2 * centre + after)
        # Whole-second UT, whole-degree centre pointing and a refracted sea-level limit.
        np.testing.assert_allclose(minimum_seconds, 0, atol=1.5)
        np.testing.assert_allclose(
            pointing.alt.deg, path["moon_alt_deg"], rtol=0, atol=0.6
        )
        np.testing.assert_allclose(
            pointing.az.deg, path["moon_az_deg"], rtol=0, atol=0.6
        )
        np.testing.assert_allclose(centre, 1737.4, rtol=0, atol=0.65)
