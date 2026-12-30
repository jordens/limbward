"""Scientific inputs and cached predictions for a serial planning session."""

import json
from contextlib import ExitStack
from functools import cached_property
from pathlib import Path

import spiceypy as spice
from astropy import units as u
from astropy.time import Time
from astropy.utils import iers

from .campaign import editable_project, issued_project, sampling_settings
from .fetch import KERNELS, astronomy_inputs, verify_astronomy
from .frame import CampaignFrame
from .ground import (
    deployment_rasters,
    height_rasters,
    instrument_offset,
    resolve_stations,
    station_aperture,
    validate_instrument,
)
from .predict import event_corridor, predict, station_terrain_map
from .preparation import extend_terrain, resolve_terrain, track_preview
from .progress import report
from .provenance import (
    astrometric_state,
    bind_prediction,
    replay_astronomy,
    verify_prediction,
)
from .station_prediction import station_epoch, station_solution
from .stations import StationGrid, propose_array
from .survey import search
from .terrain import OutsideLunarWindow, load_terrain


def corridor_key(event, ray_model):
    """Inputs shared by every station using the same regional forecast."""
    fields = (
        "reference",
        "array_reference",
        "epoch",
        "terrain_sha256",
        "astronomy_sha256",
        "sampling",
        "track_half_seconds",
        "pressure_reading",
    )
    return json.dumps(
        [
            ray_model,
            astrometric_state(event["star"]),
            *(event.get(field) for field in fields),
        ],
        sort_keys=True,
    )


class PlanningSession:
    """Own surveys, lunar terrain and forecasts for serial use within a context.

    Sessions share process-wide SPICE and IERS state. With an issued project
    as `replay`, the first astronomy access installs its verified orientation
    samples until context exit. Start a new session after replacing input files.
    """

    def __init__(self, data_directory, *, replay=None):
        self.data_directory = Path(data_directory)
        self._replay = replay
        self._kernels = [str(self.data_directory / name) for name in KERNELS]
        self._resources = ExitStack()
        self._surveys = {}
        self._terrain = None
        self._terrain_name = None
        self._corridors = {}

    def __enter__(self):
        self._resources.enter_context(iers.conf.set_temp("auto_download", False))
        # The station caches use the process-wide SPICE and IERS configuration.
        station_epoch.cache_clear()
        station_solution.cache_clear()
        return self

    def __exit__(self, *exc):
        station_epoch.cache_clear()
        station_solution.cache_clear()
        self._terrain = self._terrain_name = None
        self._surveys.clear()
        self._corridors.clear()
        self.__dict__.pop("astronomy", None)
        return self._resources.__exit__(*exc)

    @cached_property
    def astronomy(self):
        report("Checking ephemeris and Earth orientation files")
        installed = astronomy_inputs(self.data_directory)
        if self._replay is None:
            return installed
        return self._resources.enter_context(replay_astronomy(self._replay, installed))

    def find_stretch(self, star, epoch):
        time = Time(epoch)
        verify_astronomy({}, self.astronomy)
        with spice.KernelPool(self._kernels):
            report(
                "Searching for a grazing occultation within one hour of the entered UTC"
            )
            paths = search(
                [star], time - u.hour * 1, time + u.hour * 1, (-180, -90, 180, 90)
            )
        rows = (row for path in paths for row in path["rows"])
        unix = time.unix
        row = min(rows, key=lambda row: abs(row[2] - unix), default=None)
        if row is None:
            raise ValueError(
                "No grazing track for this star within one hour of the entered UTC. Check the target and UTC date."
            )
        return {
            "epoch": Time(row[2], format="unix").utc.isot + "Z",
            "reference": {"latitude": row[0], "longitude": row[1]},
        }

    def track_preview(self, event):
        verify_astronomy(event, self.astronomy)
        with spice.KernelPool(self._kernels):
            report("Calculating the regional graze limit and closest approach times")
            nodes = track_preview(event)
        if len(nodes) < 2:
            raise ValueError("This stretch is below the horizon.")
        return nodes

    def _lunar_terrain(self, name, checksums):
        if name != self._terrain_name:
            station_solution.cache_clear()
            # Release the previous grid before allocating the next one.
            self._terrain = self._terrain_name = None
            report(f"Loading lunar terrain from {name}")
            self._terrain = load_terrain(self.data_directory / name)
            self._terrain_name = name
        self._terrain.verify(checksums)
        return self._terrain

    def _survey(self, event, kind):
        if kind not in self._surveys:
            self._surveys[kind] = self._resources.enter_context(
                height_rasters(self.data_directory, kind)
            )
        return deployment_rasters(self._surveys[kind], event, kind)

    def station_view(self, project, *, defer_terrain_map=True):
        """Draw a selected site's geometry with the live project's issued contact sequences."""
        event = editable_project(project)
        issued = project["prediction"]
        verify_prediction(event, issued)
        verify_astronomy(event, self.astronomy)
        with spice.KernelPool(self._kernels):
            terrain = self._lunar_terrain(event["terrain"], event["terrain_sha256"])
            view = predict(
                CampaignFrame(event, terrain, baseline=issued),
                event["stations"],
                event["active_station"],
                surfaces=self._survey(event, "surface"),
                issued=issued,
                defer_terrain_map=defer_terrain_map,
            )
            view["event"] = event
            view["issued_project"] = project
            view["corridor"] = self._corridor(event, issued["ray_model"], terrain)
        return view

    def station_terrain_map(self, event):
        verify_astronomy(event, self.astronomy)
        with spice.KernelPool(self._kernels):
            report("Checking lunar terrain coverage along the star’s path")
            name = resolve_terrain(self.data_directory, event)
            terrain = self._lunar_terrain(name, event.get("terrain_sha256"))
            return station_terrain_map(
                dict(event, sampling=sampling_settings(event)), terrain
            )

    def _corridor(self, event, ray_model, terrain):
        key = corridor_key(event, ray_model)
        if key not in self._corridors:
            self._corridors = {key: event_corridor(event, terrain, event["sampling"])}
        return self._corridors[key]

    def predict(
        self,
        event,
        *,
        estimate_height=False,
        allow_extension=False,
        mean_limb=False,
        grid=None,
        project_only=False,
        defer_terrain_map=False,
    ):
        """Calculate a fresh campaign or just its portable station project.

        Only station edits may opt into replacing an outgrown lunar terrain crop.
        Pinned input checks still apply before any attempt to extend coverage.
        """
        sites = event.get("stations")
        if sites is None:
            grid = StationGrid(
                **{"count": event.get("station_count", 5), **(grid or {})}
            )
        event = dict(event, instrument_offset_m=instrument_offset(event))
        verify_astronomy(event, self.astronomy)
        with spice.KernelPool(self._kernels):
            name = resolve_terrain(self.data_directory, event)
            event["astronomy_sha256"] = self.astronomy
            event["terrain"] = name
            terrain = self._lunar_terrain(name, event.get("terrain_sha256"))
            validate_instrument(event["reference"])
            settings = sampling_settings(event)
            event["sampling"] = settings
            ground = self._survey(event, "ground")
            surfaces = self._survey(event, "surface")
            report("Locating the graze limit on the reference Moon")
            original = self._replay or {}
            same_grid = settings == original.get("sampling")
            same_terrain = terrain.checksums == original.get("terrain_sha256")
            baseline = (
                original.get("prediction") if same_grid and same_terrain else None
            )
            frame = CampaignFrame(event, terrain, baseline=baseline)
            placement = None
            if sites is None:
                # Batch mean-limb placement uses only the configured local rasters.
                directory = None if mean_limb else self.data_directory
                sites, placement = propose_array(frame, grid, ground, directory)
            sites, active = resolve_stations(
                event,
                sites,
                ground,
                self.data_directory,
                estimate_height=estimate_height,
            )
            apertures = [station_aperture(s, ground) for s in sites]
            while True:
                try:
                    updated = predict(
                        frame,
                        apertures,
                        None if mean_limb else active["name"],
                        surfaces=surfaces,
                        placement=placement if mean_limb else None,
                        project_only=project_only,
                        defer_terrain_map=defer_terrain_map,
                    )
                    break
                except OutsideLunarWindow:
                    if not allow_extension or "track_half_seconds" not in event:
                        raise
                    extended = extend_terrain(
                        self.data_directory, dict(event, stations=apertures)
                    )
                    if extended == name:
                        raise
                # Retry once, releasing the previous raster and keeping resolved heights.
                allow_extension = False
                del frame, terrain
                event["terrain"] = extended
                event.pop("terrain_sha256", None)
                event.pop("terrain_error_sha256", None)
                terrain = self._lunar_terrain(extended, None)
                frame = CampaignFrame(event, terrain)
            inputs = bind_prediction(updated, event, terrain)
            if project_only:
                return issued_project(updated)
            updated["corridor"] = self._corridor(inputs, updated["ray_model"], terrain)
        return updated
