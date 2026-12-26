import unittest

import numpy as np

from limbward.astrometry import CatalogueErrors, StellarModes
from limbward.clearance import Clearance
from limbward.stations import StationGrid
from limbward.transect import crossing_bands


class StationTimeline(unittest.TestCase):
    def test_missing_and_incomplete_catalogue_errors(self):
        self.assertIsNone(CatalogueErrors.from_catalogue({}, None))
        with self.assertRaises(ValueError):
            CatalogueErrors.from_catalogue({"astrometry_errors": [1] * 5}, None)

    def test_astrometry_keeps_common_time_shift_in_both_contacts(self):
        time = np.linspace(-2, 2, 401)
        grid = np.array([-1, 1])
        # Slopes of the relief are +1 and -1 m/s. One shared mode
        # shifts time by 0.1 s and cut height by 0.02 m.
        delay = np.full((2, 1), 0.1)
        height = np.full((2, 1), 0.02)
        modes = StellarModes(grid, delay, height)
        shifts = modes.contact_shifts(Clearance(time, abs(time) - 1))
        np.testing.assert_allclose(shifts, [[-0.08], [-0.12]])
        # A turn within three sigma, or outside the mode grid.
        for width in (0.02, 1.5):
            shifts = modes.contact_shifts(Clearance(time, abs(time) - width))
            self.assertEqual(shifts, [None, None])

    def test_multi_contact_band(self):
        profile = [0, 5, 2, 4, 0]
        self.assertEqual(crossing_bands(profile), [(0, 2, 2), (2, 4, 4), (4, 5, 2)])
        offsets, _ = StationGrid(2).offsets(profile)
        np.testing.assert_allclose(offsets, [2.5, 3.5])
