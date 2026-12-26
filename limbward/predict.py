"""Assemble station measurements, portable predictions and optional report geometry."""

import numpy as np
import spiceypy as spice
from astropy import units as u
from astropy.time import Time
from astropy.utils import iers

from .campaign import measurement_record, stellar_cut
from .corridor import planning_corridor
from .crests import projected_crests
from .fetch import digest
from .frame import CampaignFrame, earth_orientation
from .geometry import (
    PROFILE_REFERENCE_DISTANCE_KM,
    RAY_MODEL,
    REFERENCE_KM,
    closest_approach,
    ephemeris_time,
    ground_point,
    local_enu,
    location,
    observing_circumstances,
    pressure_ratio,
    propagated_star,
    shadow_track,
    stellar_ray,
    target_pointing,
)
from .lighting import skyline_illumination
from .map_scan import ground_scan
from .observations import observed_profiles
from .progress import report
from .provenance import prediction_provenance
from .shadow import axis_angle, depth_meridians
from .sightline import sightline
from .station_prediction import ContactScan
from .transect import crossing_bands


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


def render_station_map(frame, station):
    from .lunar_map import lunar_map, project_limb

    report("Drawing the lunar terrain and contact positions")

    return lunar_map(
        frame.scan.terrain, project_limb(station.passage, frame.basis, station.shift)
    )


def station_terrain_map(event, terrain):
    """Illustrate the issued aperture on its campaign clock, independent of other sites."""
    station = next(
        (s for s in event["stations"] if s["name"] == event["active_station"]), None
    )
    if station is None:
        raise ValueError("Select a station in the current array.")
    frame = CampaignFrame(event, terrain)
    return render_station_map(frame, frame.at_station(station))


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


def height_error_grid(event, terrain):
    """Check the optional error grid against the plan before measuring timing errors."""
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
    return expected_error_hash, error_warning


def measure(station, height_errors, warning):
    """Issue local contact measurements on the campaign clock and ground axis."""
    measured = station.passage.measurements(
        stellar=station.modes, height_errors=height_errors
    )
    record = measurement_record(measured, station.shift)
    if warning:
        record["terrain_error_warning"] = warning
    record["offset"] = float(station.offset)
    return record


def predict(
    frame,
    sites,
    active=None,
    *,
    surfaces=(),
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
    if issued is None:
        error_hash, warning = height_error_grid(frame.event, frame.scan.terrain)
    else:
        error_hash, warning = frame.event.get("terrain_error_sha256"), None
    height_errors = bool(error_hash and not warning)
    stations = {}
    records = []
    for index, aperture in enumerate(sites):
        name = aperture["name"]
        task = "Tracing the star’s path" if issued else "Calculating contact times"
        report(f"{task} at station {name}", index, len(sites), "stations")
        station = stations[name] = frame.at_station(
            aperture, stellar=issued is None or name == active
        )
        passage = station.passage
        result = (
            issued["stations"][name]
            if issued is not None
            else measure(station, height_errors, warning)
        )
        record = aperture | result
        if active is None or name == active:
            record["sightline"] = sightline(
                passage.coords,
                passage.centre.utc.isot,
                frame.scan.half_window,
                frame.scan.star,
                tuple(surfaces) if record["height_source"] != "reference" else (),
            )
        records.append(record)
    product = {
        "ray_model": RAY_MODEL,
        "provenance": issued["provenance"]
        if issued is not None
        else prediction_provenance(
            frame.scan.terrain,
            frame.event.get("astronomy_sha256", {}),
            stellar_epoch_utc=frame.event["epoch"],
            used_height_errors=height_errors,
        ),
        "terrain_error_sha256": error_hash,
        "epoch": frame.anchor.utc.isot + "Z",
        "stations": records,
        "active_station": active,
    }

    if project_only:
        return product
    report("Projecting the lunar limb onto the ground")
    product.update(array_profile(frame, stations, active, placement))
    if active is not None and not defer_terrain_map:
        product.update(render_station_map(frame, stations[active]))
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
    report("Mapping the lunar skyline onto the observing area")
    vertices = ground_scan(array, stations, transect, profile, shift)
    if vertices:
        result["map_scan"] = {
            "points": vertices,
            "epoch": centre.utc.isot + "Z",
            "height_m": selected.passage.coords[2]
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
    report("Calculating sunlight along the lunar skyline")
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
    report("Locating mountain peaks along the lunar limb")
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
            report("Aligning station tracks on the lunar limb")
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
    report("Tracing the observing corridor across the map")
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
