import unittest

import numpy as np

from limbward.clearance import INTERPOLATION_TOLERANCE, Clearance, refine


class ClearanceTests(unittest.TestCase):
    def test_subdivision_cannot_erase_a_rate_violation(self):
        # A 0.151 m change exceeds 0.12 m/s for 1 s plus 0.03 m.
        # Either half alone could be explained by that same tolerance.
        def sample(t):
            return 0.151 * (t - 0.5), t

        time = np.array([0.0, 1.0])
        curve, _, unresolved = refine(time, *sample(time), 0.12, sample)
        self.assertIn(0.5, curve.time)
        self.assertEqual(unresolved, 1)

    def test_check_interpolated_crossing_even_when_scan_budget_exhausted(self):
        time = np.array([0.0, 1.0])

        def sample(t):
            return t**2 - 0.25, t

        curve, _, unresolved = refine(time, *sample(time), 2, sample, limit=0)
        self.assertEqual(unresolved, 1)
        roots = curve.endpoints[curve.contacts]
        self.assertLess(abs(sample(roots)[0].item()), INTERPOLATION_TOLERANCE)

    def test_equal_bright_endpoints_can_enclose_a_dip(self):
        time = np.array([-0.025, 0.025])

        def sample(t):
            return 320 * t**2 - 0.1, t * 10

        curve, depth, unresolved = refine(time, *sample(time), 16, sample)
        self.assertEqual(unresolved, 0)
        np.testing.assert_allclose(depth, 10 * curve.time)
        np.testing.assert_allclose(
            curve.endpoints, [-np.sqrt(0.1 / 320), np.sqrt(0.1 / 320)], atol=0.0005
        )
        self.assertLess(max(abs(sample(curve.endpoints)[0])), INTERPOLATION_TOLERANCE)
        _, _, unresolved = refine(time, *sample(time), 16, sample, limit=0)
        self.assertEqual(unresolved, 0.05)

    def test_refined_crossing_and_coverage(self):
        curve = Clearance([0, 0.5, 1, 2], [-1, 0, 3, 3])
        check = curve.compare_sampling([0, 1, 2])
        self.assertEqual(check["max_contact_shift"], 0.25)
        self.assertEqual(check["disagreement"], 0.25)
        with self.assertRaisesRegex(ValueError, "window"):
            curve.compare_sampling([0, 1])

    def test_disagreement_includes_unmatched_intervals_with_clipped_edges(self):
        curve = Clearance(np.arange(7), [-1, 1, -1, -1, -1, 3, -1])
        check = curve.compare_sampling(curve.time[::2])
        self.assertEqual(check["disagreement"], 2.5)
        self.assertEqual(check["longest"], 1.5)
        self.assertIsNone(check["max_contact_shift"])

    def test_disagreement_tends_to_zero_at_tangency(self):
        for depth in (0, 0.001, 1):
            curve = Clearance(np.arange(3), [1, -depth, 1])
            self.assertAlmostEqual(
                curve.compare_sampling(curve.time[::2])["disagreement"],
                2 * depth / (1 + depth),
            )

    def test_clipped_window_and_short_flash(self):
        time = np.array([0, 1, 1.1, 1.2, 4])
        curve = Clearance(time, np.array([-1, -1, 1, -1, -1]))
        np.testing.assert_allclose(curve.dark, [[0, 1.05], [1.15, 4]])
        dips, gaps = curve.extrema
        np.testing.assert_array_equal(dips, [0, 3])
        np.testing.assert_array_equal(gaps, [2])
        self.assertEqual(list(curve.contacts), [1, 2])
        self.assertIsNone(curve.rates[0])
        self.assertIsNone(curve.rates[-1])
        np.testing.assert_allclose(curve.rates[1:3], [20, -20])

    def test_exact_touch_is_independent_of_clock_origin(self):
        for origin in (0, 10):
            time = origin + np.array([0, 0.1, 0.2])
            curve = Clearance(time, np.array([-0.1, 0, -0.1]))
            self.assertEqual(curve.dark, ((origin, origin + 0.2),))
            self.assertFalse(curve.contacts)
        self.assertIsNone(curve.compare_sampling(curve.time[::2])["max_contact_shift"])

    def test_two_sided_rate_at_sample(self):
        t = np.arange(-2, 3)
        self.assertEqual(Clearance(t, abs(t) - 1).rates, (-1, 1))
        corner = Clearance(t, np.array([2, 0, -1, 0, 3]))
        self.assertEqual(corner.rates, (None, None))

    def test_an_intervening_ridge_invalidates_linear_response(self):
        t = np.arange(-3.5, 4)
        c = t.copy()
        for clearance in (-1.5, 0.2):
            c[5] = clearance  # With and without another crossing.
            curve = Clearance(t, c)
            self.assertTrue(curve.linear_crossing(1, 0.5))
            self.assertFalse(curve.linear_crossing(1, 3))

    def test_finite_terrain_shift_uses_both_flanks(self):
        curve = Clearance(np.arange(6), np.array([3, 1, -1, -1.5, 0, 0.5]))
        self.assertAlmostEqual(curve.timing_scale(0, 1.25), 1)
        self.assertEqual(curve.timing_scale(0, 2), "turn")
        self.assertEqual(curve.timing_scale(1, 1), "window")

    def test_turn_precedes_missing_coverage_in_either_direction(self):
        for values in ([0.5, -0.5, -0.2], [-0.2, -0.5, 0.5]):
            curve = Clearance(np.arange(3), values)
            (contact,) = curve.contacts
            self.assertEqual(curve.timing_scale(contact, 1), "turn")
