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
from limbward.fetch import KERNELS, default_data_directory
from limbward.geometry import (
    LUNAR_FRAME,
    location,
    observing_circumstances,
    propagated_star,
    shadow_track,
    target_pointing,
    unit,
)

DATA = default_data_directory()


def path_samples(rows=slice(None)):
    event = json.loads(Path("benchmarks/spica-2024.json").read_text())
    path = np.genfromtxt(
        "benchmarks/spica-occult-path.csv",
        delimiter=",",
        names=True,
        dtype=None,
        encoding="utf-8",
    )[rows]
    sites = EarthLocation.from_geodetic(
        path["longitude_deg"] * u.deg,
        path["latitude_deg"] * u.deg,
        path["ellipsoidal_height_m"] * u.m,
    )
    times = Time(path["utc"])
    star = propagated_star(event["star"], Time(event["epoch"]))
    return path, sites, times, star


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
                solar = info["solar_cusp_angle"]
                print(f"{cusp} cusp minus Occult: {solar['degrees'] - angle:+.4f}°")
                self.assertEqual(solar["cusp"], cusp)
                self.assertAlmostEqual(solar["degrees"], angle, delta=0.05)

    def test_published_limit(self):
        path, sites, times, star = path_samples()
        with (
            iers.conf.set_temp("auto_download", False),
            spice.KernelPool([str(DATA / k) for k in KERNELS]),
        ):
            radii = []
            for seconds in (-5, 0, 5):
                projected, _, _ = shadow_track(sites, times + seconds * u.s, star)
                radii.append(np.linalg.norm(projected, axis=1))
            pointing = target_pointing(sites, times, star)
            worst = max(
                errors.max() for errors in transverse_errors(sites, times, star)
            )
            print(
                f"Maximum transverse difference over {len(path)} positions: {worst * 1000:.2f} mm"
            )
            self.assertLess(worst, RAY_ALLOWANCE)
        before, centre, after = radii
        minimum_seconds = 2.5 * (before - after) / (before - 2 * centre + after)
        print(
            f"Closest approach minus Occult: {minimum_seconds.min():+.3f} to {minimum_seconds.max():+.3f} s"
        )
        # Whole-second UT, whole-degree centre pointing and a refracted sea-level limit.
        np.testing.assert_allclose(minimum_seconds, 0, atol=1.5)
        np.testing.assert_allclose(
            pointing.alt.deg, path["moon_alt_deg"], rtol=0, atol=0.6
        )
        np.testing.assert_allclose(
            pointing.az.deg, path["moon_az_deg"], rtol=0, atol=0.6
        )
        np.testing.assert_allclose(centre, 1737.4, rtol=0, atol=0.65)


if __name__ == "__main__":
    if not all((DATA / k).is_file() for k in KERNELS):
        raise SystemExit("Prepare the reference kernels with python -m limbward.fetch")
    unittest.main()
