"""Match and reduce contacts against a portable prediction."""

import csv
import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np
from astropy import units as u
from astropy.time import Time

from limbward.batch import main as issue
from limbward.comparison import comparison_axes
from limbward.fetch import KERNELS, default_data_directory
from limbward.reduction import main as reduce_cli
from limbward.reduction import match_contacts, reduce_contacts, score_recording

DATA = default_data_directory()


class ContactMatching(unittest.TestCase):
    def test_complete_recording_scores_unpaired_flash_and_rejects_gaps(self):
        rows = [{"adopted_kind": k} for k in "DRD"]
        score_recording(rows, [1, 4, 6], [[0, 2], [2.25, 4.5]])
        self.assertEqual(rows[0]["disagreement_to_next_s"], 0.25)
        self.assertEqual(rows[1]["disagreement_to_next_s"], 0.5)
        self.assertNotIn("disagreement_to_next_s", rows[-1])
        with self.assertRaises(ValueError):
            score_recording(rows[::2], [1, 6], [])

    def test_reduction_clock_floors_before_midnight(self):
        profile = {
            "epoch": "2026-03-26T23:59:59.9998",
            "seconds": [0.0, 0.1],
            "angle_deg": [1, 2],
            "ray_m": [0, 1],
            "records": [{"indices": [0], "observer": "A"}],
        }
        clock, _, label, _ = comparison_axes([profile])
        self.assertIn("23:59:00 UTC", label)
        self.assertAlmostEqual(clock[0][0], 59.9998, places=6)

    def test_missing_contact_does_not_shift_the_remaining_pairings(self):
        self.assertEqual(
            match_contacts([0, 0.7, 3.1], ["D", "D", "R"], [0.6, 3], ["D", "R"], 1),
            {1: 0, 2: 1},
        )

    def test_dense_flash_preserves_order_when_closest_contact_is_needed_later(self):
        # A greedy nearest-D assignment would consume the final disappearance first.
        self.assertEqual(
            match_contacts(
                [0.0625, 0.078125, 0.09375], "DRD", [0, 0.03125, 0.09375], "DRD", 0.0625
            ),
            {0: 0, 1: 1, 2: 2},
        )


@unittest.skipUnless(
    all((DATA / k).is_file() for k in (*KERNELS, "ldem_16.lbl", "ldem_16.img")),
    "requires the standard reference data",
)
class IssuedContacts(unittest.TestCase):
    def test_issue_reopen_and_reduce_one_aperture(self):
        event = json.loads(Path("benchmarks/paint-rock-2024.json").read_text())
        site = event["stations"][0]
        event["stations"] = [site]
        event["terrain"] = "ldem_16.lbl"
        event.pop("observations")
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            source, saved = root / "event.json", root / "issued.json"
            source.write_text(json.dumps(event))
            with patch.object(
                sys,
                "argv",
                [
                    "predict",
                    str(source),
                    str(saved),
                    "--data",
                    str(DATA),
                    "--project-only",
                    "--station-step",
                    "0.25",
                ],
            ):
                issue()
            project = json.loads(saved.read_text())
            prediction = project["prediction"]
            station = prediction["stations"][site["name"]]
            # Use a complete interval from this calculation as a synthetic recording.
            start, end = max(
                (
                    pair
                    for pair in station["dark"]
                    if station["window"][0] < pair[0] < pair[1] < station["window"][1]
                ),
                key=lambda pair: pair[1] - pair[0],
            )
            epoch = Time(project["timeline_epoch"])
            epoch.precision = 6
            observed = root / "recording.csv"
            with observed.open("w", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(
                    [
                        "station",
                        "observed_utc",
                        "reported_kind",
                        "adopted_kind",
                        "time_accuracy_s",
                    ]
                )
                for t, raw, adopted in [
                    (start, "D", "D"),
                    ((start + end) / 2, "R", "R"),
                    (end, "D", "R"),
                ]:
                    writer.writerow(
                        [site["name"], (epoch + t * u.s).isot + "Z", raw, adopted, 0.1]
                    )
            reduce_cli(
                [
                    str(saved),
                    str(observed),
                    "--data",
                    str(DATA),
                    "--output",
                    str(root / "result.1"),
                    "--gate",
                    "0.75",
                ]
            )
            with (root / "result.1.csv").open() as stream:
                first, unmatched, last = csv.DictReader(stream)
            self.assertIn(
                "Pairing gate ±0.75 s",
                (root / "result.1.svg").read_text(encoding="utf-8"),
            )
            self.assertEqual(unmatched["pairing_gate"], "0.75")
            self.assertEqual((last["reported_kind"], last["adopted_kind"]), ("D", "R"))
            self.assertEqual(unmatched["calculated_utc"], "")
            self.assertTrue(np.isfinite(float(unmatched["ray_minus_skyline_m"])))
            for row in (first, last):
                self.assertLess(abs(float(row["observed_minus_calculated_s"])), 1e-6)
                self.assertLess(abs(float(row["ray_minus_skyline_m"])), 1)
            # A failed second replacement restores the previous CSV.
            (root / "failed.csv").write_text("previous reduction")
            (root / "failed.svg").mkdir()
            station["sampling_comparison"]["unresolved"] = 0.017
            saved.write_text(json.dumps(project))
            with (
                self.assertWarnsRegex(UserWarning, "17 ms"),
                self.assertRaises(OSError),
            ):
                reduce_cli(
                    [
                        str(saved),
                        str(observed),
                        "--data",
                        str(DATA),
                        "--output",
                        str(root / "failed"),
                    ]
                )
            self.assertEqual((root / "failed.csv").read_text(), "previous reduction")
            project["stations"][0]["height"] += 100
            with self.assertRaisesRegex(ValueError, "inputs differ"):
                reduce_contacts(project, [first], DATA, 1)
            del prediction["provenance"]["replay_sha256"]
            with self.assertRaisesRegex(ValueError, "predates replay"):
                reduce_contacts(project, [first], DATA, 1)
            for model in ("solar-monopole-midpoint", "unknown", None):
                prediction["ray_model"] = model
                with self.assertRaisesRegex(ValueError, "issued ray model"):
                    reduce_contacts(project, [], DATA, 1)
