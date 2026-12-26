"""Prepare a nominal terrain transect for an event near a known grazing limit."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from functools import cached_property

import numpy as np
import spiceypy as spice
from astropy import units as u
from astropy.time import Time
from astropy.utils import iers

from .astrometry import CatalogueErrors, StellarModes
from .campaign import measurement_record, stellar_cut
from .corridor import mean_limit, planning_corridor
from .crests import projected_crests
from .fetch import digest
from .geometry import (
    PROFILE_REFERENCE_DISTANCE_KM,
    RAY_MODEL,
    REFERENCE_KM,
    closest_approach,
    ephemeris_time,
    ground_point,
    ground_transect,
    local_enu,
    location,
    observing_circumstances,
    pressure_ratio,
    propagated_star,
    shadow_track,
    stellar_ray,
    target_pointing,
    unit,
)
from .ground import station_aperture
from .lighting import skyline_illumination
from .map_scan import ground_scan
from .observations import observed_profiles
from .provenance import prediction_provenance
from .shadow import axis_angle, depth_meridians
from .sightline import sightline
from .station_prediction import ContactScan, StationPass
from .transect import crossing_bands


def earth_orientation(epoch):
    _, status = epoch.get_delta_ut1_utc(return_status=True)
    if status < 0:
        raise ValueError("event is outside Earth-orientation table coverage")
    return {
        iers.FROM_IERS_B: "final",
        iers.FROM_IERS_A: "rapid",
        iers.FROM_IERS_A_PREDICTION: "forecast",
    }[int(status)]


def daily_orientation_error(table, day, field, unit):
    """Error of the adopted daily value, using the matching final or rapid series."""
    i = np.searchsorted(table["MJD"].value, day)
    if i == len(table) or table["MJD"][i].value != day:
        return None
    row = table[i]
    error = "e_" + field
    if error not in table.colnames:
        flag = "UT1Flag" if field == "UT1_UTC" else "PolPMFlag"
        if flag not in table.colnames:
            return None
        if row[flag] == "B":
            final = iers.IERS_B.open()
            j = np.searchsorted(final["MJD"].value, day)
            if (
                j == len(final)
                or final["MJD"][j].value != day
                or final[field][j] != row[field]
            ):
                return None
            row = final[j]
        else:
            error += "_A"
    if error in row.colnames:
        value = row[error].to_value(unit)
        if np.isfinite(value) and value > 0:
            return float(value)
    return None


def orientation_scales(centre, site):
    table = iers.earth_orientation_table.get()
    day = int(np.floor(centre.utc.mjd))
    speed = 7.292115e-5 * np.hypot(site.x, site.y).to_value(u.m)
    dut = centre.delta_ut1_utc
    result = {"ut1_minus_utc_ms": 1000 * dut, "ut1_applied_east_m": speed * dut}
    if (error := daily_orientation_error(table, day, "UT1_UTC", u.s)) is not None:
        result.update(ut1_error_ms=1000 * error, ut1_site_error_m=speed * error)
    xp, yp = table.pm_xy(centre)
    result["pole_offset_mas"] = np.hypot(xp, yp).to_value(u.mas)
    errors = [
        daily_orientation_error(table, day, field, u.mas) for field in ("PM_x", "PM_y")
    ]
    if None not in errors:
        result["pole_errors_mas"] = errors
        # Polar x rotates about terrestrial y, and polar y about terrestrial x.
        levers = [np.hypot(site.x, site.z), np.hypot(site.y, site.z)]
        result["pole_site_errors_m"] = [
            lever.to_value(u.m) * value * u.mas.to(u.rad)
            for lever, value in zip(levers, errors, strict=True)
        ]
    return result


def station_record(name, site, offset):
    return {
        "name": name,
        "offset": float(offset),
        "latitude": site.lat.deg,
        "longitude": site.lon.deg,
        "height": site.height.to_value(u.m),
    }


def scan_tangent(radial, starward):
    """Orient the central limb tangent along three successive samples in one frame."""
    tangent = unit(np.cross(starward[1], radial[1]))
    if (radial[2] - radial[0]) @ tangent < 0:
        tangent = -tangent
    return tangent


def nearest_utc_minute(instant):
    """Choose the nearer civil minute boundary, including across a leap second."""
    utc = instant.utc.ymdhms
    minute = datetime(utc.year, utc.month, utc.day, utc.hour, utc.minute, tzinfo=UTC)
    start, end = Time([minute, minute + timedelta(minutes=1)])
    length = round((end - start).sec)
    return start if utc.second < length / 2 else end


def reference_basis(origin, origin_time, star):
    """Orient the lunar map at closest approach to the campaign's WGS84 origin."""
    radial, rays = depth_meridians(
        *shadow_track(origin, origin_time + np.arange(-1, 2) * u.s, star)
    )
    return np.stack((radial[1], scan_tangent(radial, rays), rays[1]))


def campaign_axes(origin, origin_time, star, basis):
    ref_radial = basis[0]
    receive = ephemeris_time(origin_time)
    earth, _ = spice.spkpos("EARTH", receive, "J2000", "NONE", "SSB")
    site_offset, _ = origin.get_gcrs_posvel(origin_time)
    _, ra, dec = spice.recrad(stellar_ray(star, earth + site_offset.xyz.to_value(u.km)))
    sky = target_pointing(origin, origin_time, star)
    return {
        "reference_closest_approach": origin_time.utc.isot + "Z",
        "star_radec_deg": np.degrees([ra, dec]).tolist(),
        "star_altaz_deg": [sky.alt.deg, sky.az.deg],
        "lunar_origin_deg": [
            float(np.degrees(np.arcsin(ref_radial[2]))),
            float(np.degrees(np.arctan2(ref_radial[1], ref_radial[0]))),
        ],
    }


def render_station_map(passage, basis, shift):
    from .lunar_map import lunar_map, project_limb

    return lunar_map(passage.scan.terrain, project_limb(passage, basis, shift))


def station_terrain_map(event, terrain):
    """Illustrate the issued aperture on its campaign clock, independent of other sites."""
    station = next(
        (s for s in event["stations"] if s["name"] == event["active_station"]), None
    )
    if station is None:
        raise ValueError("Select a station in the current array.")
    epoch = Time(event["epoch"])
    star = propagated_star(event["star"], epoch)
    seed = location(event.get("array_reference", event["reference"]))
    origin, instant, _ = mean_limit(seed, epoch, star)
    basis = reference_basis(origin, instant, star)
    scan = ContactScan.from_sampling(
        terrain, star, event["sampling"], pressure_ratio(event)
    )
    passage = scan.at_station(station, event["epoch"])
    shift = (passage.centre - Time(event["timeline_epoch"])).to_value(u.s)
    return render_station_map(passage, basis, shift)


def synoptic_tracks(stations, active, mean_angle):
    """Station ray tracks and shared display ranges in the campaign's lunar frame."""
    tracks = {}
    reference_bounds = []
    sphere_bounds = []
    max_contacts = 1
    half = stations[active].passage.scan.half_window
    grid = np.linspace(-half, half, int(np.ceil(half)) + 1)
    for name, station in stations.items():
        passage = station.passage
        curve = passage.curve
        # Include every contact when sampling the otherwise smooth stellar track.
        samples = np.union1d(grid, curve.endpoints)
        track = shadow_track(
            passage.site,
            passage.centre + samples * u.s,
            passage.scan.star,
            pressure_scale=passage.scan.pressure_scale,
        )
        angles = np.degrees(axis_angle(*depth_meridians(*track)))
        angles += 360 * round((mean_angle - angles.mean()) / 360)
        heights = np.linalg.norm(track.projected, axis=1) - REFERENCE_KM
        tracks[name] = np.column_stack(
            (samples + station.shift, angles, heights)
        ).tolist()

        # Express all skylines in the mean-limit datum before combining extents.
        edge = -curve.value / 1000
        ray_height = np.interp(0, samples, heights)
        if name == active:
            zero = ray_height
        reference_bounds.extend((edge.min() + ray_height, edge.max() + ray_height))
        above_sphere = edge + np.interp(curve.time, samples, heights)
        sphere_bounds.extend((above_sphere.min(), above_sphere.max()))
        for _, _, count in crossing_bands(edge):
            max_contacts = max(max_contacts, count)

    return {
        "station_limb_tracks": tracks,
        "plot_limits": {
            "relief_km": [
                min(reference_bounds) - zero - 0.1,
                max(reference_bounds) - zero + 0.1,
            ],
            "sphere_km": [min(sphere_bounds) - 0.1, max(sphere_bounds) + 0.1],
            "contacts": max_contacts,
        },
    }


@dataclass(frozen=True)
class Station:
    """An aperture and its passage on the shared campaign clock."""

    aperture: dict
    passage: StationPass
    shift: float
    modes: StellarModes | None

    @property
    def contacts(self):
        """Unclipped contact times on the campaign clock."""
        curve = self.passage.curve
        return curve.endpoints[curve.contacts] + self.shift

    def profile(self):
        """Project the solved clearance on this aperture's local ground axis."""
        passage = self.passage
        scan = passage.scan
        axis = ground_transect(
            passage.site,
            passage.centre.reshape(1),
            scan.star,
            pressure_scale=scan.pressure_scale,
        )
        transect = scan.transect(passage.site, axis, passage.centre)
        curve = passage.curve
        return transect, transect.project(curve.time, curve.value, passage.depth)


class CampaignFrame:
    """Shared campaign frame, uncertainty inputs and aperture measurements."""

    def __init__(self, event, terrain, ground=(), surfaces=()):
        self.ground, self.surfaces = ground, surfaces
        self.event = event
        pressure_scale = pressure_ratio(event)
        epoch = Time(event["epoch"])
        # Reject an out-of-range search before solving the limit.
        earth_orientation(epoch)
        error_hash = None
        error_warning = None
        try:
            if terrain.error_path is not None and terrain.error_path.is_file():
                error_hash = digest(terrain.error_path)
        except OSError as exc:
            error_warning = str(exc)
        expected_error_hash = event.get("terrain_error_sha256", error_hash)
        if expected_error_hash != error_hash:
            error_warning = "The lunar height-error grid differs from the saved plan."
        star = propagated_star(event["star"], epoch)
        seed = location(event.get("array_reference", event["reference"]))
        # Standard air fixes the campaign axes across edits to measured pressure.
        origin, origin_time, normal = mean_limit(seed, epoch, star)
        anchor = (
            Time(event["timeline_epoch"])
            if event.get("timeline_epoch")
            else nearest_utc_minute(origin_time)
        )
        anchor.precision = 6
        self.epoch, self.anchor = epoch, anchor
        self.origin, self.origin_time, self.normal = origin, origin_time, normal
        self.origin_xyz = origin.itrs.cartesian.xyz.to_value(u.m)
        self.scan = ContactScan.from_sampling(
            terrain, star, event["sampling"], pressure_scale
        )
        self.use_height_errors = bool(error_hash and not error_warning)
        self.error_warning = error_warning
        self.expected_error_hash = expected_error_hash
        self.catalogue_errors = CatalogueErrors.from_catalogue(event["star"], epoch)

    @cached_property
    def basis(self):
        return reference_basis(self.origin, self.origin_time, self.scan.star)

    @cached_property
    def placement_axis(self):
        """Use measured air for placement while the campaign origin stays fixed."""
        site, centre, axis = self.origin, self.origin_time, self.normal
        if self.scan.pressure_scale != 1:
            seed = location(self.event.get("array_reference", self.event["reference"]))
            site, centre, axis = mean_limit(
                seed,
                self.epoch,
                self.scan.star,
                pressure_scale=self.scan.pressure_scale,
            )
        return site, axis, centre

    @cached_property
    def mean_transect(self):
        return self.scan.transect(*self.placement_axis)

    @cached_property
    def mean_profile(self):
        return self.mean_transect.profile(self.scan.terrain, with_depth=True)

    def displacement(self, site):
        """ITRS displacement from the campaign origin in metres."""
        return site.itrs.cartesian.xyz.to_value(u.m) - self.origin_xyz

    def stellar_modes(self, point, instant):
        if self.catalogue_errors is None:
            return None
        return self.catalogue_errors.project(
            point,
            instant,
            self.scan.star,
            self.scan.half_window,
            pressure_scale=self.scan.pressure_scale,
        )

    def measure(self, station):
        """Issue local contact measurements on the campaign clock and ground axis."""
        measured = station.passage.measurements(
            stellar=station.modes, height_errors=self.use_height_errors
        )
        record = measurement_record(measured, station.shift)
        if self.error_warning:
            record["terrain_error_warning"] = self.error_warning
        record["offset"] = float(self.displacement(station.passage.site) @ self.normal)
        return record

    def predict(
        self,
        sites,
        active=None,
        *,
        issued=None,
        placement=None,
        project_only=False,
        defer_terrain_map=False,
    ):
        """Use resolved apertures for an issued project or a report at the selected site."""
        if (issued is not None or active is not None) and not any(
            site["name"] == active for site in sites
        ):
            raise ValueError("Choose a station in the issued array.")
        stations = {}
        records = []
        for site in sites:
            name = site["name"]
            aperture = station_aperture(site, self.ground)
            passage = self.scan.at_station(aperture, self.event["epoch"])
            shift = (passage.centre - self.anchor).to_value(u.s)
            modes = (
                self.stellar_modes(passage.site, passage.centre)
                if issued is None or name == active
                else None
            )
            station = stations[name] = Station(aperture, passage, shift, modes)
            result = (
                issued["stations"][name]
                if issued is not None
                else self.measure(station)
            )
            record = aperture | result
            if active is None or name == active:
                record["sightline"] = sightline(
                    passage.coords,
                    passage.centre.utc.isot,
                    self.scan.half_window,
                    self.scan.star,
                    tuple(self.surfaces)
                    if record["height_source"] != "reference"
                    else (),
                )
            records.append(record)
        product = {
            "ray_model": RAY_MODEL,
            "provenance": issued["provenance"]
            if issued is not None
            else prediction_provenance(
                self.scan.terrain,
                self.event.get("astronomy_sha256", {}),
                stellar_epoch_utc=self.event["epoch"],
                used_height_errors=self.use_height_errors,
            ),
            "terrain_error_sha256": self.expected_error_hash,
            "epoch": self.anchor.utc.isot + "Z",
            "stations": records,
            "active_station": active,
        }

        if project_only:
            return product
        product.update(array_profile(self, stations, active, placement))
        if active is not None and not defer_terrain_map:
            selected = stations[active]
            product.update(
                render_station_map(selected.passage, self.basis, selected.shift)
            )
        return product


def ground_projection(array, stations, transect, profile, selected):
    """Express a local profile in campaign offsets and geographic coordinates."""
    site, centre, axis = transect.site, transect.centre, transect.axis
    shift = selected.shift if selected else (centre - array.anchor).to_value(u.s)
    origin, normal = array.origin, array.normal
    east, north, _ = local_enu(origin)
    azimuth = np.degrees(np.arctan2(normal @ east, normal @ north)) % 360
    local_zero = array.displacement(site) @ normal
    offset_scale = axis @ normal
    result = {
        "transect_delay_s": profile.delay.tolist(),
        "offset_reference": {
            "latitude": origin.lat.deg,
            "longitude": origin.lon.deg,
            "height": origin.height.to_value(u.m),
            "azimuth_deg": float(azimuth),
            "local_zero_m": float(local_zero),
            "offset_scale": float(offset_scale),
        },
        "transect": [
            station_record("zero", site, 0),
            station_record("+1 km", ground_point(site, axis, 1000), 1000),
        ],
        "profile": np.column_stack(
            (
                profile.time + shift,
                local_zero + profile.offset * offset_scale,
            )
        ).tolist(),
    }
    vertices = ground_scan(array, stations, transect, profile, shift)
    if vertices:
        result["map_scan"] = {
            "points": vertices,
            "epoch": centre.utc.isot + "Z",
            "height_m": selected.aperture["height"]
            if selected
            else round(site.height.to_value(u.m), 3),
            "dark_bearing": (azimuth + 180) % 360,
        }
    return result


def array_profile(array, stations, active, placement):
    """Project an already resolved array on the selected aperture or mean limb."""
    event, scan = array.event, array.scan
    terrain, star, pressure_scale = scan.terrain, scan.star, scan.pressure_scale
    half_window = scan.half_window
    selected = stations[active] if active is not None else None
    transect, profile = (
        selected.profile() if selected else (array.mean_transect, array.mean_profile)
    )
    site, centre = transect.site, transect.centre
    centre.precision = 6
    circumstances = observing_circumstances(
        site, centre, star, event["star"], pressure_scale=pressure_scale
    )
    circumstances.update(orientation_scales(centre, site))
    anchor = array.anchor
    shift = selected.shift if selected else (centre - anchor).to_value(u.s)
    seconds = transect.time
    sphere_height = REFERENCE_KM - np.linalg.norm(transect.track.projected, axis=1)
    terrain_height = profile.relief - 1000 * np.interp(
        profile.time, seconds, sphere_height
    )
    circumstances["skyline_above_sphere_m"] = [
        terrain_height.min(),
        terrain_height.max(),
    ]
    cut = campaign_axes(array.origin, array.origin_time, star, array.basis)
    modes = selected.modes if selected else array.stellar_modes(site, centre)
    if modes is not None:
        cut["stellar_cut"] = stellar_cut(modes, shift)
    stride = scan.subdivisions if selected else 1
    receive = ephemeris_time(centre + seconds * u.s)
    distance_km = spice.clight() * (receive - transect.track.lunar_epochs)
    plane_km = np.sqrt(distance_km**2 - np.sum(transect.track.projected**2, axis=1))
    angle = np.degrees(transect.angle)
    angle += angle[0] % 360 - angle[0]
    cut["axis_angle_track"] = np.column_stack((seconds + shift, angle)).tolist()
    cut["height_arcsec_per_km"] = 3600 * np.degrees(1 / np.interp(0, seconds, plane_km))
    cut["profile_reference_distance_km"] = PROFILE_REFERENCE_DISTANCE_KM
    circumstances["skyline_sun_range_deg"], cut["skyline_sunlight"] = (
        skyline_illumination(
            terrain,
            *transect.track,
            profile.relief[::stride],
            profile.depth[::stride],
        )
    )
    if event.get("observations"):
        cut["observed_profiles"] = observed_profiles(
            event["observations"],
            star,
            terrain,
            event["sampling"]["step"],
            pressure_scale=pressure_scale,
        )
    cut["crests"] = projected_crests(
        terrain,
        seconds + shift,
        *transect.track,
        profile.relief,
        prominence=event.get("crest_prominence_m"),
    )
    if selected:
        cut["lunar_map_epoch"] = anchor.utc.isot + "Z"
        if len(stations) > 1:
            cut.update(synoptic_tracks(stations, active, angle.mean()))
    return {
        "title": event["title"],
        "source": f"{terrain.description}.",
        "closest_approach": centre.utc.isot + "Z",
        "relief": profile.relief.tolist(),
        "sphere_height_km": sphere_height.tolist(),
        "limb_depth_km": (profile.depth / 1000).tolist(),
        **cut,
        "circumstances": circumstances,
        "earth_orientation": earth_orientation(centre),
        "star": event["star"]["source"],
        "placement": placement
        or "Station timelines use the selected instrument coordinates and ellipsoidal heights.",
        "station_step_seconds": 2 * half_window / (scan.intervals * scan.subdivisions),
        **ground_projection(array, stations.values(), transect, profile, selected),
    }


def event_corridor(event, terrain, sampling):
    pressure_scale = pressure_ratio(event)
    epoch = Time(event["epoch"])
    star = propagated_star(event["star"], epoch)
    site = location(event.get("array_reference", event["reference"]))
    centre = closest_approach(site, epoch, star, pressure_scale=pressure_scale)
    try:
        scan = ContactScan.from_sampling(terrain, star, sampling, pressure_scale)
        return planning_corridor(site, centre, scan, event.get("track_half_seconds"))
    except (ValueError, np.linalg.LinAlgError) as error:
        return {"nodes": [], "reason": str(error)}


if __name__ == "__main__":
    from .batch import main

    main()
