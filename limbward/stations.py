"""Choose an observing array and project its offsets onto geographic station positions."""

from dataclasses import dataclass

import numpy as np

from .campaign import station_code
from .geometry import geodetic_coordinates, ground_point
from .ground import instrument_height
from .progress import report, station_height
from .station_prediction import closest_ray_height
from .transect import interesting_span


@dataclass(frozen=True)
class StationGrid:
    count: int
    centre: float | None = None
    spacing: float | None = None
    minimum: int | None = None

    def __post_init__(self):
        if type(self.count) is not int or not 1 <= self.count <= 64:
            raise ValueError("station_count must be an integer between one and 64")
        if self.spacing is not None and not (0 < self.spacing < np.inf):
            raise ValueError("station spacing must be positive and finite")
        if self.centre is not None and not np.isfinite(self.centre):
            raise ValueError("station centre must be finite")

    @property
    def automatic(self):
        return self.centre is None or self.spacing is None

    def offsets(self, profile=None):
        centre, spacing = self.centre, self.spacing
        if self.automatic:
            low, high, crossings = interesting_span(profile, self.minimum)
            if centre is None:
                centre = (low + high) / 2
            if spacing is None:
                spacing = (high - low) / self.count
            rule = f"Widest band with at least {crossings} nominal crossings: {low:.0f} to {high:.0f} m."
        else:
            rule = "Observer-selected centre and spacing."
        offsets = centre + spacing * (np.arange(self.count) - (self.count - 1) / 2)
        return offsets, rule


def propose_array(frame, grid, ground, directory=None):
    """Place and name apertures outermost first on the adopted mean-limb transect."""
    event, scan = frame.event, frame.scan
    report("Finding station positions along the lunar limb profile")
    offsets, placement = grid.offsets(
        frame.mean_profile.offset if grid.automatic else None
    )
    site, axis, _ = frame.placement_axis
    sites = []
    for index, offset in enumerate(offsets, 1):
        point = ground_point(site, axis, offset)
        station = {
            "latitude": point.lat.deg,
            "longitude": point.lon.deg,
        }
        with station_height(index, len(offsets)):
            sites.append(
                instrument_height(
                    station,
                    ground,
                    event["reference"]["height"],
                    event["instrument_offset_m"],
                    directory,
                )
            )
    report("Ordering stations by closest approach to the lunar limb")
    sites.sort(
        key=lambda s: closest_ray_height(
            geodetic_coordinates(s),
            scan.star,
            event["epoch"],
            scan.pressure_scale,
        ),
        reverse=True,
    )
    for i, station in enumerate(sites):
        station["name"] = station_code(i)
    return sites, placement
