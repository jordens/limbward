import unittest
from datetime import UTC, datetime
from xml.etree import ElementTree

from limbward.contact_table import contact_tables


class ContactTable(unittest.TestCase):
    def test_station_clock_rolls_over_without_resetting_plot_seconds(self):
        epoch = datetime(2026, 12, 31, 23, 58, 59, 750000, tzinfo=UTC)
        site = {
            "name": "B",
            "window": [0, 62],
            "dark": [[0, 60.25], [61, 62]],
            "clipped": [True, True],
        }
        _, summary = contact_tables([site], epoch=epoch, assigned="B")
        table = ElementTree.fromstring(summary)
        self.assertEqual(table.findtext(".//strong"), "2026-12-31 23:58:59.750 UTC")
        buttons = table.findall(".//button")
        self.assertEqual([b.text for b in buttons], ["60.250", "61.000"])
        self.assertEqual(buttons[0].get("data-utc"), "R 2027-01-01 00:00:00.000 UTC")
        self.assertEqual(buttons[0].get("data-contact"), "1")
        self.assertIn("≥ 1.000", "".join(table.itertext()))

    def test_contact_times_and_following_duration_round_independently(self):
        site = {"name": "A", "dark": [[1.00049, 2.00051]]}
        array, _ = contact_tables([site], active_station="A")
        table = ElementTree.fromstring(array)
        times = [button.text for button in table.findall(".//tbody//button")]
        self.assertEqual(times, ["1.000", "2.001"])
        self.assertEqual(table.findtext(".//td[@class='interval']"), "1.000")

    def test_bright_gap_belongs_to_reappearance_and_window_edges_are_not_contacts(self):
        site = {
            "name": "A",
            "dark": [[0, 3], [8, 12]],
            "clipped": [True, True],
            "penetration_m": [4, 6],
            "clearance_m": [2.5],
        }
        table, _ = contact_tables([site], active_station="A")
        rows = ElementTree.fromstring(table).findall(".//tbody/tr")
        self.assertEqual(
            [
                ["".join(td.itertext()).strip() for td in row.findall("td")]
                for row in rows
            ],
            [["R", "3.000", "5.000", "-2.5"], ["D", "8.000", "≥ 4.000", "≥ +6.0"]],
        )
        # Map highlights use indices in the original sequence, including window edges.
        self.assertEqual(
            [row.find(".//button").get("data-contact") for row in rows], ["1", "2"]
        )
        self.assertIn(
            "dark at window start · duration ≥ 3.000 s · penetration ≥ 4.0 m", table
        )

    def test_entirely_dark_window_has_bounds_without_contacts(self):
        site = {"name": "A", "dark": [[-5, 6.0009]], "clipped": [True, True]}
        table, _ = contact_tables([site])
        self.assertIn("Dark throughout this window · duration ≥ 11.000 s", table)
        self.assertNotIn("<td>D</td>", table)
        self.assertNotIn("<td>R</td>", table)

    def test_only_complete_intervals_below_the_fresnel_length_are_flagged(self):
        site = {
            "name": "A",
            "dark": [[1, 2], [4, 5], [6, 8]],
            "clipped": [False, True],
            "penetration_m": [4, 10, 3],
            "clearance_m": [2, 12],
        }
        table, _ = contact_tables([site], fresnel_length_m=10)
        for value in ("+4.0 †", "-2.0 †", "+10.0", "-12.0", "≥ +3.0"):
            self.assertIn(f">{value}</td>", table)
