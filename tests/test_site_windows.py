import json
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import numpy as np
import spiceypy as spice
from astropy import units as u
from astropy.time import Time
from astropy.utils import iers
from matplotlib.markers import TICKUP
from scipy.integrate import quad

from limbward.astrometry import CatalogueErrors
from limbward.campaign import editable_project, issued_project, measurement_record
from limbward.clearance import Clearance
from limbward.comparison import comparison_axes
from limbward.fetch import KERNELS, default_data_directory
from limbward.figures import report_figure
from limbward.frame import CampaignFrame, earth_orientation, nearest_utc_minute
from limbward.geometry import (
    atmospheric_offset,
    bright_limb_gap,
    location,
    moving_ray,
    pressure_ratio,
    propagated_star,
    shadow_track,
    unit,
)
from limbward.ground import station_aperture
from limbward.observations import observed_profiles
from limbward.orientation import orientation_rows, saved_orientation
from limbward.predict import orientation_scales, predict
from limbward.profile import draw_terrain_profile, focus_contacts, profile_figure
from limbward.report_notes import astrometry_notes
from limbward.session import PlanningSession
from limbward.station_prediction import ContactScan
from limbward.station_tracks import (
    contact_edge_difference_m,
    count_guide_reference,
    draw_station_limb,
    matched_angle_clock,
)
from limbward.terrain import OutsideLunarWindow, load_terrain

DATA = default_data_directory()


def timeline_panels(event):
    return {
        axis.get_label(): axis for axis in profile_figure(event, timeline=True).axes
    }


class CampaignClock(unittest.TestCase):
    def test_depth_colours_share_the_visible_skyline_and_crest_range(self):
        event = {
            "relief": [0, 0, 0, 0],
            "limb_depth_km": [150, -34, 20, 20],
            "crests": {
                "depth_unit": "km",
                "markers": [(1, -10, -34), (2, -500, 140), (3, -10, 78)],
            },
        }
        for right, limit in [(2, 40), (3, 80)]:
            axis = report_figure(3).subplots()
            axis.set(xlim=(1, right), ylim=(-0.1, 0.1))
            draw_terrain_profile(axis, event, np.arange(4), standalone=False)
            crests, skyline = axis.collections
            self.assertEqual(crests.get_clim(), (-limit, limit))
            np.testing.assert_allclose(
                skyline.get_colors()[1], crests.to_rgba(-34), atol=1 / 255
            )

    def test_observer_note_uses_adopted_iers_series_or_applied_rotation(self):
        site = location({"latitude": 52.4, "longitude": 13.5, "height": 87})
        with iers.conf.set_temp("auto_download", False):
            table = iers.earth_orientation_table.get()
            final = iers.IERS_B.open()
            for flag in ("B", "I", "P"):
                indices = np.flatnonzero(table["UT1Flag"] == flag)
                if not len(indices):
                    continue
                i = indices[len(indices) // 2]
                day = table["MJD"][i]
                epoch = Time(day.value + 0.25, format="mjd")
                measured = orientation_scales(epoch, site)
                source = earth_orientation(epoch)
                rows = orientation_rows(epoch)
                with iers.earth_orientation_table.set(saved_orientation(rows)):
                    replay = Time(epoch.utc.isot)
                    self.assertEqual(orientation_scales(replay, site), measured)
                    self.assertEqual(earth_orientation(replay), source)
                published = (
                    final["e_UT1_UTC"][np.searchsorted(final["MJD"], day)]
                    if flag == "B"
                    else table["e_UT1_UTC_A"][i]
                )
                self.assertAlmostEqual(
                    measured["ut1_error_ms"], published.to_value(u.ms)
                )
                campaign = {"earth_orientation": earth_orientation(epoch)}
                (note,) = astrometry_notes(campaign, {}, measured)
                self.assertIn("east–west", note.text)
                self.assertIn("polar-motion uncertainties", note.text)
                del measured["ut1_error_ms"], measured["pole_errors_mas"]
                (note,) = astrometry_notes(campaign, {}, measured)
                self.assertIn("UT1−UTC", note.text)
                self.assertIn("polar-motion tilt", note.text)

    def test_timeline_reads_outermost_first_even_when_ground_offsets_disagree(self):
        event = {
            "epoch": "2027-01-01T00:00:00Z",
            "profile": [[-1, 0], [1, 0]],
            "stations": [
                {"name": "B", "dark": [], "offset": 1, "closest_ray_height_km": -2},
                {"name": "A", "dark": [], "offset": -1, "closest_ray_height_km": 0.1},
            ],
        }

        def top_to_bottom():
            axis = timeline_panels(event)["timeline"]
            return [
                label.get_text()
                for label in sorted(
                    axis.get_yticklabels(),
                    key=lambda label: axis.transData.transform(label.get_position())[1],
                    reverse=True,
                )
            ]

        self.assertEqual(top_to_bottom(), ["A", "B"])
        del event["stations"][0]["closest_ray_height_km"]
        self.assertEqual(top_to_bottom(), ["B", "A"])

    def test_synoptic_projection_preserves_contacts_and_frames_terrain(self):
        # A scans angles 14, 11, 10 at seconds 0, 2, 4. B reaches 11 at second 21.
        event = {
            "active_station": "A",
            "axis_angle_track": [[0, 14], [2, 11], [4, 10]],
            "profile": [[0, 0], [2, 0], [4, 0]],
            "relief": [0, 1000, 0],
            "sphere_height_km": [0, 0, 0],
            "stations": [
                {"name": "A", "dark": [], "clipped": [False, False]},
                {"name": "B", "dark": [[21, 22]], "clipped": [False, False]},
            ],
            "station_limb_tracks": {
                "A": [[0, 14, 0], [2, 11, 0], [4, 10, 0]],
                "B": [[20, 10, 100], [21, 11, 1], [22, 12, 2], [23, 13, 90]],
            },
        }

        def display():
            axis = report_figure(3).subplots()
            clock = matched_angle_clock(event)
            axis.set_ylim(-0.2, 1.1)
            draw_station_limb(axis, event, clock, inspect=False)
            contacts = [
                x
                for line in axis.lines
                if line.get_marker() == TICKUP
                for x in line.get_xdata()
            ]
            self.assertLess(axis.get_ylim()[1], 3)
            self.assertGreaterEqual(axis.get_ylim()[1], 2)
            return clock, contacts

        clock, contacts = display()
        self.assertIsNotNone(clock)
        np.testing.assert_allclose(contacts, [2, 4 / 3])
        self.assertAlmostEqual(contact_edge_difference_m(event), 4000 / 3)
        event["epoch"] = "2026-01-01T00:00:00Z"
        panels = timeline_panels(event)
        limb, timeline, counts = panels["limb"], panels["timeline"], panels["counts"]
        self.assertAlmostEqual(limb.bbox.xmax, counts.bbox.xmin)
        self.assertEqual(counts.get_xlim()[0], 0)
        self.assertAlmostEqual(limb.bbox.ymin, timeline.bbox.ymax)
        self.assertEqual(limb.get_xlim(), (0, 4))
        ticks = [float(tick.get_text()) for tick in limb.get_xticklabels()]
        self.assertGreaterEqual(len(ticks), 4)
        np.testing.assert_allclose(np.diff(ticks), np.diff(ticks)[0])
        # A quarter of the *angular* span (14° → 13°) takes only 2/3 s.
        xy = limb.transData.transform([(0, 0), (2 / 3, 0), (4, 0)])[:, 0]
        self.assertAlmostEqual((xy[1] - xy[0]) / (xy[2] - xy[0]), 0.25)
        self.assertGreaterEqual(timeline.get_xlim()[1], 22)
        self.assertTrue(focus_contacts(event, panels))
        low, high = limb.get_xlim()
        self.assertLess(low, 4 / 3)  # B's contact on A's angle-registered clock.
        self.assertLess(high, 4)
        self.assertGreater(timeline.get_xlim()[1], 22)  # B's actual reception UTC.
        # A reaches closest approach at 11 degrees. Shortening B's coverage
        # only moves the guide once that angle falls outside the overlap.
        event["station_limb_tracks"]["B"][0][1] = 10.5
        self.assertEqual(count_guide_reference(event), (11, 2))
        event["sphere_height_km"] = [-1, -2, -4]
        counts = timeline_panels(event)["counts"]
        (guide,) = (line for line in counts.lines if line.get_label() == "B")
        np.testing.assert_allclose(guide.get_ydata(), 1 - 2)
        event["station_limb_tracks"]["B"][0][1] = 11.5
        event["station_limb_tracks"]["B"][1][1] = 11.75
        np.testing.assert_allclose(count_guide_reference(event), (11.5, 5 / 3))
        event["station_limb_tracks"]["B"][1][1] = 11
        event["sphere_height_km"] = [0, 0, 0]
        event["station_limb_tracks"]["B"][2][1] = 15
        clock, contacts = display()
        self.assertIsNone(clock)
        np.testing.assert_equal(contacts, [11, 15])
        panels = timeline_panels(event)
        limb, synoptic = panels["limb"], panels["synoptic"]
        self.assertAlmostEqual(
            limb.bbox.height / np.ptp(limb.get_ylim()),
            synoptic.bbox.height / np.ptp(synoptic.get_ylim()),
        )
        self.assertTrue(focus_contacts(event, panels))
        self.assertLess(synoptic.get_xlim()[0], 11)
        self.assertGreater(synoptic.get_xlim()[1], 15)
        event["axis_angle_track"][-1][1] = 16
        self.assertIsNone(matched_angle_clock(event))
        self.assertIsNone(count_guide_reference(event))
        self.assertIsNone(contact_edge_difference_m(event))

    def test_round_across_midnight_and_leap_second(self):
        for utc, minute in (
            ("2026-12-30T23:59:30", "2026-12-31T00:00"),
            ("2016-12-31T23:59:30.4", "2016-12-31T23:59"),
            ("2016-12-31T23:59:60", "2017-01-01T00:00"),
        ):
            self.assertEqual(nearest_utc_minute(Time(utc)), Time(minute))


class MovingMoon(unittest.TestCase):
    def test_photon_at_passage(self):
        direction = np.array([[0.0, 0.0, 1.0]])
        anchor = np.array([[1737.0, 2.0, 4.0]])
        for speed in (-30.0, 0.0, 30.0):
            velocity = speed * np.array([[0.8, 0.0, 0.6]])
            track = moving_ray(anchor, direction, velocity, np.zeros(1))
            for depth in (-200.0, 0.0, 200.0):
                photon = anchor + depth * direction
                moon = -velocity * depth / 299792.458
                relative = photon - moon
                np.testing.assert_allclose(
                    relative - np.sum(relative * track.starward) * track.starward,
                    track.projected,
                    rtol=0,
                    atol=1e-10,
                )


class AtmosphericPath(unittest.TestCase):
    def test_incoming_asymptote_at_low_altitude(self):
        site = location({"longitude": 0, "latitude": 0, "height": 0})
        times = Time(["2019-03-26T03:30"])
        with iers.conf.set_temp("auto_download", False):
            position, _ = site.get_gcrs_posvel(times)
            up = unit(
                position.xyz.to_value(u.m).T[0]
            )  # Geodetic normal at the equator.
            east = unit(np.cross([0, 0, 1], up))
            altitudes = np.deg2rad([0.0, 0.1, 2.3, 5.0, 10.0, 17.0, 45.0, 85.0, 90.0])
            rays = up * np.sin(altitudes[:, None]) + east * np.cos(altitudes[:, None])
            offset = atmospheric_offset(site, up, rays)
            reading = {
                "hpa": 1013.25,
                "height": 840,
                "latitude": 0,
                "longitude": 0,
                "utc": "2019-03-26T03:30:00Z",
            }
            scale = pressure_ratio({"pressure_reading": reading})
            measured = atmospheric_offset(site, up, rays, scale)
            np.testing.assert_allclose(measured, offset * np.exp(0.1))

        # First moment of ray curvature, integrated along straight-ray distance
        # in scale heights, independently of the expansion in height.
        radius = 6371000 / 8400

        def moment(s, altitude):
            r = np.sqrt(radius**2 + 2 * radius * s * np.sin(altitude) + s**2)
            return s * np.exp(radius - r) * radius / r

        for altitude, ray, actual in zip(altitudes, rays, offset, strict=True):
            expected = (
                2.3
                * quad(moment, 0, np.inf, args=(altitude,))[0]
                * (up - ray * np.sin(altitude))
            )
            self.assertLess(np.linalg.norm(1000 * actual - expected), 0.00017)


class BrightLimb(unittest.TestCase):
    def test_quarter_moon_and_conjunction(self):
        eye = np.array([0.0, 0.0, 384400.0])
        east = np.array([1.0, 0.0, 0.0])
        sun = 1.496e8 * east
        self.assertEqual(bright_limb_gap(eye, sun, east), 0.0)
        # At quadrature the central meridian is the terminator. The opposite
        # limb is one apparent lunar radius away, up to solar parallax.
        radius = 3600 * np.degrees(np.arcsin(1737.4 / eye[2]))
        self.assertAlmostEqual(bright_limb_gap(eye, sun, -east), radius, delta=0.1)
        self.assertIsNone(bright_limb_gap(eye, -1000 * eye, east))


@unittest.skipUnless(
    all((DATA / f).exists() for f in [*KERNELS, "ldem_16.lbl", "ldem_16.img"]),
    "integration test requires limbward.fetch",
)
class StationWindows(unittest.TestCase):
    def test_moved_station_extends_lunar_coverage_at_the_resolved_height(self):
        event = dict(
            json.loads(Path("events/berlin.json").read_text()),
            terrain="ldem_16.lbl",
            scouting={"ground": [], "surface": []},
            sampling={"half_window": 80, "step": 1, "station_step": 0.25},
            track_half_seconds=90,
            stations=[{"name": "Moved", "latitude": 52.33283, "longitude": 13.17559}],
        )
        cropped = load_terrain(DATA / event["terrain"])
        cropped.checksums = {"small.tif": "old"}
        event["terrain_sha256"] = cropped.checksums
        event["terrain_error_sha256"] = "old errors"
        with (
            PlanningSession(DATA) as session,
            patch("limbward.session.resolve_terrain", return_value="small.tif"),
            patch(
                "limbward.session.load_terrain",
                side_effect=[cropped, load_terrain(DATA / event["terrain"])],
            ),
            patch.object(cropped, "radii", side_effect=OutsideLunarWindow),
            patch(
                "limbward.session.extend_terrain", return_value=event["terrain"]
            ) as extend,
            patch(
                "limbward.ground.lookup_surface",
                return_value={"height": 75.2, "source": "survey"},
            ) as lookup,
        ):
            with self.assertRaises(OutsideLunarWindow):
                session.predict(event, project_only=True)
            extend.assert_not_called()
            lookup.reset_mock()
            saved = session.predict(event, allow_extension=True, project_only=True)
            lookup.assert_called_once()
            extend.assert_called_once()
            self.assertEqual(extend.call_args.args[1]["stations"][0]["height"], 76.2)
        self.assertEqual(saved["stations"][0]["height"], 76.2)
        self.assertNotEqual(saved["terrain_sha256"], event["terrain_sha256"])
        self.assertIsNone(saved["terrain_error_sha256"])
        self.assertNotIn("height", event["stations"][0])

    def test_explicit_batch_grid_needs_no_transect_or_remote_heights(self):
        event = dict(
            json.loads(Path("events/berlin.json").read_text()),
            terrain="ldem_16.lbl",
            scouting={"ground": [], "surface": []},
            sampling={"half_window": 80, "step": 1, "station_step": 0.25},
        )
        with (
            PlanningSession(DATA) as session,
            patch.object(ContactScan, "transect", side_effect=AssertionError),
            patch("limbward.ground.lookup_surface", side_effect=AssertionError),
        ):
            with self.assertRaisesRegex(ValueError, "station_count"):
                session.predict(event, grid={"count": 65})
            project = session.predict(
                event,
                mean_limb=True,
                project_only=True,
                grid={"count": 3, "centre": 140, "spacing": 150},
            )
        sites = project["stations"]
        self.assertEqual([s["name"] for s in sites], ["A", "B", "C"])
        self.assertTrue(all(s["height_source"] == "reference" for s in sites))
        results = project["prediction"]["stations"]
        np.testing.assert_allclose(
            [results[s["name"]]["offset"] for s in sites], [290, 140, -10], atol=0.01
        )

    def test_local_flash_survives_clock_change_and_missing_height_errors(self):
        event = json.loads(Path("events/berlin.json").read_text())
        star = propagated_star(event["star"], Time(event["epoch"]))
        terrain = load_terrain(DATA / "ldem_16.lbl")
        scan = ContactScan(terrain, star, 2, 4, 1)
        with (
            iers.conf.set_temp("auto_download", False),
            spice.KernelPool([str(DATA / k) for k in KERNELS]),
        ):
            passage = scan.at_station(event["reference"], event["epoch"])
            time = np.arange(-2, 3, dtype=float)

            def measure(distance):
                trial = replace(passage, curve=Clearance(time, distance))
                return trial.measurements(height_errors=Path("missing.tif"))

            empty = measurement_record(measure(np.ones(5)), 45)
            self.assertEqual(empty["dark"], [])
            self.assertNotIn("contact_angle_deg", empty)

            measured = measure(np.array([-2.0, -1, 1, -1, -2]))
            record = measurement_record(measured, 45)
            self.assertEqual(record["window"], [43, 47])
            self.assertEqual(record["clipped"], [True, True])
            self.assertEqual(record["dark"], [[43, 44.5], [45.5, 47]])
            self.assertTrue(record["terrain_error_warning"])
            self.assertEqual(record["clearance_time"], [45])
            self.assertEqual(record["penetration_m"], [2, 2])
            self.assertEqual(record["radial_rate_m_s"], [[None, -2], [2, None]])

    def test_cut_covariance_matches_perturbed_stellar_rays(self):
        event = json.loads(Path("events/berlin.json").read_text())
        site = location(event["reference"])
        epoch = Time(event["epoch"])
        times = epoch + np.array([-1, 0, 1]) * u.s
        catalogue = dict(
            event["star"],
            astrometry_errors=[0.3, 0.3, 0.1, 0.2, 0.2],
            astrometry_correlations=[0, 0, 0, 0, 0, 0, 0, -0.8, 0, 0],
        )
        star = propagated_star(catalogue, epoch)
        with (
            iers.conf.set_temp("auto_download", False),
            spice.KernelPool([str(DATA / k) for k in KERNELS]),
        ):
            errors = CatalogueErrors.from_catalogue(catalogue, epoch)
            projected = errors.project(site, epoch, star, half_window=1)
            p, ray, _ = shadow_track(site, times, star)
            radial = unit(p[1])
            tangent = np.cross(ray[1], radial)
            velocity = 500 * (p[2] - p[0])
            trials = []
            perturbations = [
                ("ra_deg", 0.3 / (3.6e6 * np.cos(np.radians(catalogue["dec_deg"])))),
                ("dec_deg", 0.3 / 3.6e6),
                ("parallax_mas", 0.1),
                ("pm_ra_cosdec_mas_yr", 0.2),
                ("pm_dec_mas_yr", 0.2),
            ]
            for key, sigma in perturbations:
                positions = []
                for sign in (-1, 1):
                    trial = dict(catalogue, **{key: catalogue[key] + sign * sigma})
                    pos, _, _ = shadow_track(
                        site, times[1:2], propagated_star(trial, epoch)
                    )
                    positions.append(pos[0])
                delta = 500 * (positions[1] - positions[0])
                shift = delta @ tangent / (velocity @ tangent)
                trials.append([shift, delta @ radial - shift * (velocity @ radial)])
        jacobian = np.asarray(trials).T
        correlation = np.eye(5)
        correlation[2, 3] = correlation[3, 2] = -0.8
        expected = jacobian @ correlation @ jacobian.T
        modes = np.stack((projected.delay[1], projected.height[1]))
        np.testing.assert_allclose(modes @ modes.T, expected, rtol=0.001)
        responses = modes @ np.linalg.inv(errors.basis) * catalogue["astrometry_errors"]
        np.testing.assert_allclose(responses, jacobian, rtol=0.001, atol=1e-7)

    def test_selecting_distant_station_preserves_contacts(self):
        event = json.loads(Path("events/berlin.json").read_text())
        sites = [
            {
                "name": "East",
                "longitude": 13.17559,
                "latitude": 52.33283,
                "height": 76.2,
                "height_source": "Copernicus GLO-90",
                "mapped_surface": {
                    "dataset": "GLO-90",
                    "source": "Copernicus GLO-90",
                    "height": 75.2,
                    "kind": "surface",
                },
                "height_test_m": 10,  # Obsolete manual override in a saved station.
            },
            {"name": "West", "longitude": 10, "latitude": 53.72036, "height": 0},
        ]
        terrain = load_terrain(DATA / "ldem_16.lbl")
        event["sampling"] = {"step": 1, "station_step": 1, "half_window": 150}
        with (
            iers.conf.set_temp("auto_download", False),
            spice.KernelPool([str(DATA / k) for k in KERNELS]),
        ):
            apertures = [station_aperture(site, ()) for site in sites]
            views = [
                predict(
                    CampaignFrame(
                        dict(event, timeline_epoch=event["epoch"])
                        if active is sites[0]
                        else event,
                        terrain,
                    ),
                    apertures,
                    active["name"],
                )
                for active in sites
            ]
            nearby = dict(sites[0], name="Ground", height=0, height_source="manual")
            nearby.pop("mapped_surface")
            local = predict(
                CampaignFrame(event, terrain), [apertures[0], nearby], nearby["name"]
            )
            self.assertEqual(local["map_scan"]["height_m"], nearby["height"])
            # The independent station clock must recover the plotted UTCs.
            view = views[0]
            star = propagated_star(event["star"], Time(event["epoch"]))
            scan = ContactScan.from_sampling(
                terrain, star, event["sampling"], pressure_ratio(event)
            )
            local_pass = scan.at_station(sites[0], event["epoch"])
            shift = (local_pass.centre - Time(view["epoch"])).sec
            np.testing.assert_allclose(
                local_pass.curve.time + shift,
                np.asarray(view["profile"])[:, 0],
                rtol=0,
                atol=1e-6,
            )
            # Away from crossings, an inverted clearance sign would be visible.
            samples = [80, 150, 210]
            times = np.asarray(view["profile"])[samples, 0]
            recording = dict(
                sites[0],
                epoch=view["epoch"],
                records=[{"observer": "East", "observed_s": times.tolist()}],
            )
            profiles = observed_profiles(
                [recording],
                star,
                terrain,
                1,
                pressure_ratio(event),
            )
            (x,), (base,), _, _ = comparison_axes(profiles)
            profile = profiles[0]
            indices = profile["records"][0]["indices"]
            origin = Time(
                (Time(view["epoch"]) + times[0] * u.s).utc.strftime("%Y-%m-%dT%H:%M:00")
            )
            np.testing.assert_allclose(
                x[indices],
                times + (Time(view["epoch"]) - origin).sec,
                atol=1e-6,
                rtol=0,
            )
            np.testing.assert_allclose(
                (np.asarray(profile["edge_m"]) - base)[indices],
                np.asarray(view["relief"])[samples],
                atol=1e-4,
                rtol=0,
            )
            # The reduction reports ray minus skyline at the recorded UTCs.
            np.testing.assert_allclose(
                profile["records"][0]["ray_minus_skyline_m"],
                -np.asarray(view["relief"])[samples],
                atol=1e-4,
                rtol=0,
            )
        # A portable project can be recomputed in batch with the same station results.
        original = issued_project(dict(views[0], event=event))
        batch_input = dict(
            editable_project(original),
            terrain="ldem_16.lbl",
            scouting={"ground": [], "surface": []},
        )
        with PlanningSession(DATA) as session:
            with patch.object(ContactScan, "transect", side_effect=AssertionError):
                compact = session.predict(batch_input, project_only=True)
            editor = session.predict(batch_input, defer_terrain_map=True)
            self.assertNotIn("lunar_map_png", editor)
            self.assertEqual(editor["epoch"], views[0]["epoch"])
            self.assertEqual(
                issued_project(editor)["prediction"]["stations"],
                compact["prediction"]["stations"],
            )
            saved = issued_project(editor)
            provenance = saved["prediction"]["provenance"]
            # A different application build must not invalidate physical inputs.
            provenance["software"] = {"limbward": "earlier build"}
            self.assertEqual(
                provenance["stellar_propagation_epoch_utc"], saved["epoch"]
            )
            self.assertEqual(provenance["lunar_frame"], "MOON_ME_DE440_ME421")
            selected = dict(saved, active_station=saved["stations"][-1]["name"])
            for change in (
                {"array_reference": dict(saved["reference"], height=1234)},
                {"star": dict(saved["star"], astrometry_errors=[0.1] * 5)},
                {"terrain_error_sha256": "changed"},
            ):
                with (
                    self.subTest(field=next(iter(change))),
                    self.assertRaisesRegex(ValueError, "Recalculate"),
                ):
                    session.station_view(selected | change)
            with self.assertRaisesRegex(ValueError, "Choose a station"):
                session.station_view(dict(saved, active_station="missing"))
            with (
                patch(
                    "limbward.station_prediction.StationPass.measurements",
                    side_effect=AssertionError,
                ),
                patch("limbward.ground.ground_sample", side_effect=AssertionError),
            ):
                detail_view = session.station_view(selected, defer_terrain_map=False)
            self.assertEqual(
                detail_view["lunar_contact_positions"],
                views[1]["lunar_contact_positions"],
            )
            self.assertEqual(
                detail_view["provenance"], saved["prediction"]["provenance"]
            )
            self.assertEqual(detail_view["issued_project"], selected)
            # Switching to West reuses issued contacts on the original campaign
            # clock but must draw West's own sightline and stellar uncertainties.
            west = detail_view["stations"][-1]
            self.assertEqual(
                west["dark"], saved["prediction"]["stations"]["West"]["dark"]
            )
            self.assertEqual(west["sightline"], views[1]["stations"][-1]["sightline"])
            np.testing.assert_allclose(
                detail_view["stellar_cut"]["sigma_m"],
                views[1]["stellar_cut"]["sigma_m"],
            )
            detail = session.station_terrain_map(editable_project(saved))
            self.assertEqual(
                detail["lunar_contact_positions"], views[0]["lunar_contact_positions"]
            )
        self.assertEqual(
            compact["prediction"]["stations"], original["prediction"]["stations"]
        )
        east, west = views[0]["stations"]
        for view in views:
            response = np.asarray(view["circumstances"]["aperture_enu_m_per_m"])
            # The projection of an orthonormal terrestrial frame spans both
            # sky-plane axes, up to small light-path corrections.
            np.testing.assert_allclose(response.T @ response, np.eye(2), atol=0.01)
        self.assertNotIn("height_test_m", compact["stations"][0])
        for view in views:
            project = issued_project(dict(view, event=event))
            self.assertNotIn("prediction", editable_project(project))
            for site in sites:
                issued = project["prediction"]["stations"][site["name"]]
                self.assertEqual(len(issued["dark"]), len(issued["penetration_m"]))
                self.assertEqual(len(issued["dark"]), len(issued["fresnel_s"]))
                if issued["dark"]:
                    self.assertEqual(
                        len(issued["dark"]), len(issued["radial_rate_m_s"])
                    )
            self.assertNotIn("lunar_map_png", project["prediction"])
        panels = [timeline_panels(view) for view in views]
        reference_limits = []
        for view, axes in zip(views, panels, strict=True):
            low, high = axes["limb"].get_ylim()
            edge = np.asarray(view["relief"]) / 1000
            self.assertLess(low, edge.min())
            self.assertGreater(high, edge.max())
            sphere = view["sphere_height_km"]
            reference_limits.append(np.array([low, high]) - sphere[len(sphere) // 2])
        np.testing.assert_allclose(*reference_limits, atol=1e-6)
        np.testing.assert_allclose(
            panels[0]["counts"].get_xlim(), panels[1]["counts"].get_xlim()
        )
        self.assertEqual(views[1]["epoch"], "2026-12-30T02:19:00.000000Z")
        rebase = (Time(views[1]["epoch"]) - Time(views[0]["epoch"])).sec
        for view in views:
            c = view["circumstances"]
            seconds, angle = np.asarray(view["axis_angle_track"]).T
            self.assertTrue(np.all(np.diff(seconds) > 0))
            self.assertTrue(np.all(np.diff(angle) < 0) or np.all(np.diff(angle) > 0))
            for site in view["stations"]:
                samples, angles, _ = np.asarray(
                    view["station_limb_tracks"][site["name"]]
                ).T
                contacts = np.ravel(site["dark"])
                np.testing.assert_array_equal(
                    samples[np.searchsorted(samples, contacts)], contacts
                )
                self.assertLess(abs(angles.mean() - angle.mean()), 180)
            self.assertTrue(0.49 < view["height_arcsec_per_km"] < 0.59)
            self.assertEqual(view["profile_reference_distance_km"], 384400)
            # Riedel's independently published phase and dark southern graze.
            self.assertEqual(round(100 * c["disc_illuminated_fraction"]), 57)
            low, high = c["skyline_sun_range_deg"]
            self.assertLess(low, high)
            self.assertLess(high, 0)
        self.assertGreater(east["window"][0] - west["window"][0], 150)
        self.assertEqual(views[0]["lunar_origin_deg"], views[1]["lunar_origin_deg"])
        self.assertEqual(views[0]["star_radec_deg"], views[1]["star_radec_deg"])
        self.assertEqual(views[0]["star_altaz_deg"], views[1]["star_altaz_deg"])
        self.assertEqual(
            views[0]["reference_closest_approach"],
            views[1]["reference_closest_approach"],
        )
        self.assertEqual(
            views[0]["offset_reference"]["azimuth_deg"],
            views[1]["offset_reference"]["azimuth_deg"],
        )
        for i, view in enumerate(views):
            self.assertAlmostEqual(
                view["offset_reference"]["local_zero_m"], view["stations"][i]["offset"]
            )
        self.assertGreater(len(east["dark"]), 1)
        self.assertGreater(len(west["dark"]), 1)
        for a, b in zip(views[0]["stations"], views[1]["stations"], strict=True):
            self.assertEqual(a["offset"], b["offset"])
            np.testing.assert_allclose(
                a["dark"], np.asarray(b["dark"]) + rebase, atol=1e-8, rtol=0
            )
            np.testing.assert_allclose(
                a["window"], np.asarray(b["window"]) + rebase, atol=1e-8, rtol=0
            )
