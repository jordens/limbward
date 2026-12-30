import json
import tempfile
import unittest
from pathlib import Path

from astropy.time import Time
from astropy.utils import iers

from limbward.campaign import calculation_inputs, read_project
from limbward.clearance import Clearance
from limbward.fetch import FILES, KERNELS, AstronomyChanged, verify_astronomy
from limbward.geometry import RAY_MODEL
from limbward.provenance import check_passage, replay_astronomy
from limbward.report_notes import light_path_notes, numerical_notes, prediction_change
from limbward.roads import configured_road_extract, station_roads


class CampaignFiles(unittest.TestCase):
    def test_unresolved_search_and_failed_crossing_are_reported_separately(self):
        prediction = read_project(Path("events/berlin.project.json").read_bytes())[
            "prediction"
        ]
        budget = prediction["provenance"]["numerical_allowances"]
        self.assertAlmostEqual(sum(budget.values()), 0.10)
        site = {
            "name": "Trial",
            "contact_clearance": [[None, -0.128]],
            "sampling_comparison": {"unresolved": 0.017, "disagreement": 0},
        }
        selected = {
            "name": "Selected",
            "contact_clearance": [],
            "sampling_comparison": {"unresolved": 0},
        }
        (note,) = numerical_notes([selected, site], budget)
        self.assertNotIn("Selected", note.text)
        self.assertIn("Trial", note.text)
        self.assertIn("17 ms", note.text)
        self.assertIn("0.128 m", note.text)

    def test_recalculation_preserves_apertures_and_independent_terrain_choice(self):
        path = Path("events/berlin.project.json")
        fresh, project = calculation_inputs(path, terrain="auto", recalculate=False)
        event, current = calculation_inputs(path, terrain=None, recalculate=True)
        self.assertIn("prediction", project)
        self.assertNotIn("prediction", current)
        self.assertNotIn("prediction", event)
        self.assertNotIn("astronomy_sha256", event)
        self.assertNotIn("iers_data_version", event)
        self.assertEqual(event["terrain_sha256"], project["terrain_sha256"])
        self.assertEqual(event["stations"], fresh["stations"])
        self.assertNotIn("terrain_sha256", fresh)
        self.assertEqual(fresh["astronomy_sha256"], project["astronomy_sha256"])

    def test_replay_checks_contacts_on_the_issued_clock(self):
        curve = Clearance([0, 1, 2], [-1, -1, 1])
        saved = {"window": [10, 12], "dark": [[10, 11.5]], "clipped": [True, False]}
        check_passage("A", saved, curve, 10)
        saved["dark"][0][1] += 0.020
        with self.assertRaisesRegex(ValueError, "Station A"):
            check_passage("A", saved, curve, 10)

    def test_recalculation_scores_only_common_coverage(self):
        old = {"window": [-3, 3], "dark": [[-3, 2]], "closest_ray_height_km": 1}
        new = {
            "name": "A",
            "window": [-2, 4],
            "dark": [[-2, 0], [0.25, 2], [3, 4]],
            "closest_ray_height_km": 0.998,
        }
        summary = prediction_change(old, new)
        self.assertIn("+1.000 s", summary)
        self.assertIn("-2.00 m", summary)
        self.assertIn("0.250 s", summary)
        self.assertIn("5.000 s", summary)

    def test_issued_forecast_is_local_to_replay(self):
        project = read_project(Path("events/berlin.project.json").read_bytes())
        installed = project["astronomy_sha256"] | {"finals2000A.all": "later"}
        with iers.conf.set_temp("auto_download", False):
            current = iers.earth_orientation_table.get()
            with replay_astronomy(project, installed):
                epoch = Time("2026-12-30T00:00:00")
                self.assertAlmostEqual(epoch.delta_ut1_utc, -0.1203303)
                self.assertEqual(
                    epoch.get_delta_ut1_utc(return_status=True)[1],
                    iers.FROM_IERS_A_PREDICTION,
                )
            self.assertIs(iers.earth_orientation_table.get(), current)
        project["prediction"]["provenance"]["orientation"]["PM_x"][1] += 0.1
        with (
            self.assertRaisesRegex(ValueError, "inputs differ"),
            replay_astronomy(project, installed),
        ):
            pass

    def test_ray_displacements_preserve_axes_and_legacy_magnitude(self):
        campaign = {"ray_model": RAY_MODEL, "active_station": "B"}
        shifts = dict.fromkeys(
            ("space_motion", "parallax", "solar_bending", "atmosphere", "lunar_centre"),
            (0, 0),
        )
        shifts["solar_bending"] = [-0.0084, 11237.56]
        _, table = light_path_notes(campaign, {}, {"ray_shifts_m": shifts})
        self.assertIn("station B", table.text)
        self.assertIn(
            ("Sun-deflected ray − undeflected ray", "−0.0084", "+11,238"),
            table.displacements,
        )
        (legacy,) = light_path_notes(campaign, {}, {"solar_bending_m": 2})
        self.assertIn("2 m", legacy.text)
        self.assertFalse(legacy.displacements)

    def test_moved_stations_select_the_local_extract(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            for name, west in (("original", 10), ("scouted", 11)):
                path = directory / f"{name}-roads.geojson"
                path.touch()
                path.with_suffix(".geojson.state").write_text(
                    json.dumps(
                        {
                            "bbox": {
                                "xmin": west,
                                "xmax": west + 1,
                                "ymin": 50,
                                "ymax": 51,
                            }
                        }
                    )
                )
            plan = {"scouting": {"roads": "original-roads.geojson"}}
            stations = [{"latitude": 50.5, "longitude": 11.5}]
            campaign = {"stations": stations, "event": plan}
            self.assertEqual(
                station_roads(campaign, directory, download=False).name,
                "scouted-roads.geojson",
            )
            stations.append({"latitude": 50.5, "longitude": 10.5})
            self.assertIsNone(station_roads(campaign, directory, download=False))

    def test_kernel_identity_for_new_and_saved_plans(self):
        installed = {"de440s.bsp": "different revision"}
        with self.assertRaisesRegex(ValueError, "de440s.bsp"):
            verify_astronomy({}, installed)
        verify_astronomy({"astronomy_sha256": installed}, installed)
        reference = {
            Path(url).name: hash_
            for url, hash_ in FILES.items()
            if Path(url).name in KERNELS
        }
        with self.assertRaisesRegex(AstronomyChanged, "table"):
            verify_astronomy(
                {"astronomy_sha256": reference}, dict(reference, table="updated")
            )
        with self.assertRaises(ValueError) as rejected:
            verify_astronomy({"astronomy_sha256": reference}, installed)
        self.assertNotIsInstance(rejected.exception, AstronomyChanged)

    def test_scouting_defaults_travel_with_a_saved_plan(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            plan = json.loads(Path("events/berlin.json").read_bytes())
            plan["scouting"] = {"roads": "local.geojson"}
            self.assertIsNone(configured_road_extract(plan, directory))
            extract = directory / "local.geojson"
            extract.touch()
            relocated = directory / "deployment.json"
            relocated.write_text(json.dumps(plan))
            self.assertEqual(
                configured_road_extract(
                    read_project(relocated.read_bytes()), directory
                ),
                extract,
            )
            plan["scouting"]["roads"] = str(extract)
            self.assertIsNone(configured_road_extract(plan, directory))
