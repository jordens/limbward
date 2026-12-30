"""Radial limb of native LOLA elevation cells at a specified limb angle."""

from functools import cached_property
from pathlib import Path
from typing import ClassVar

import numpy as np
import rasterio
from scipy.ndimage import map_coordinates

from .clearance import SKYLINE_TOLERANCE
from .fetch import digest
from .geometry import REFERENCE_KM

POLAR_SOURCES = {
    -1: "https://pgda.gsfc.nasa.gov/data/LOLA_20mpp/LDEM_60S_60MPP_ADJ.TIF",
    1: "https://pgda.gsfc.nasa.gov/data/LOLA_20mpp_NP/LDEM_60N_60MPP_ADJ.TIF",
}


def adjusted_product(source, pole):
    url = POLAR_SOURCES[pole]
    product = url.rsplit("/", 1)[1]
    history = f"ldem_60{'n' if pole == 1 else 's'}_final_adj_60mpp_surf.grd"
    tags = source.tags()
    return (
        Path(source.name).name == product
        or tags.get("SOURCE") == url
        or history in tags.get("NC_GLOBAL#history", "")
    )


def height_error_paths(path, pole):
    """Local crop and parent grid, in preference order for fresh calculations."""
    product = POLAR_SOURCES[pole].rsplit("/", 1)[1]
    return path.with_suffix(".errors.tif"), path.with_name(
        product.replace(".TIF", "_ERR.TIF")
    )


def polar_coordinates(points, pole):
    """Dimensionless map (X,Y)/(2R) for unit mean-Earth directions."""
    xy = points[..., [1, 0]] / (1 + pole * points[..., 2:])
    xy[..., 1] *= -pole
    return xy


class OutsideLunarWindow(ValueError):
    """The native raster can be extended to cover the requested rays."""


class TerrainUnavailable(ValueError):
    """The saved lunar raster cannot be used for this calculation."""


def terrain_checksums(path):
    """Fingerprint the selected raster, including the image named by a PDS label."""
    files = [path]
    if path.suffix.lower() == ".lbl":
        with rasterio.open(path) as source:
            files = [
                Path(f)
                for f in source.files
                if Path(f).suffix.lower() in {".lbl", ".img"}
            ]
    return {f.name: digest(f) for f in files}


def load_terrain(path):
    grid = CylindricalLola(path) if path.suffix.lower() == ".lbl" else PolarLola(path)
    grid.checksums = terrain_checksums(path)
    return grid


def interpolate(a, b, c, d, u, v):
    """Height, corner maximum and coordinate-slope bounds on a unit patch."""
    height = (1 - v) * (a + u * (b - a)) + v * (c + u * (d - c))
    return (
        height,
        np.maximum.reduce([a, b, c, d]),
        np.maximum(abs(b - a), abs(d - c)),
        np.maximum(abs(c - a), abs(d - b)),
    )


class LolaTerrain:
    error_paths = ()
    parent_url = None

    def display_radii(self, points):
        """Bilinear radii for the crest image; missing terrain appears as NaN."""
        return self.patch(points)[0]

    def verify(self, expected):
        if expected is not None and expected != self.checksums:
            raise TerrainUnavailable(
                f"The lunar terrain ({', '.join(self.checksums)}) differs from the saved plan."
            )

    def radii(self, radial, starward, *, sides=False, depth_m=None, ray_radius=None):
        """Bound the maximum projected radius and optionally record its signed depth."""
        best = self.patch(radial)[0]
        owner, lo, hi, speed = self.patch_intervals(radial, starward, best, sides)
        if sides:
            best = np.repeat(best, 2)
        if depth_m is not None:
            depth = depth_m.reshape(best.shape)
            depth.fill(0)  # Initial attained radius is at tangency.
        while lo.size:
            mid = (lo + hi) / 2
            points = (
                np.cos(mid)[:, None] * radial[owner]
                + np.sin(mid)[:, None] * starward[owner]
            )
            radii, high, slope = self.patch(points)
            index = 2 * owner + (mid > 0) if sides else owner
            projected = radii * np.cos(mid)
            if depth_m is not None:
                depth[index[projected > best[index]]] = np.inf
            np.maximum.at(best, index, projected)
            if depth_m is not None:
                wins = projected == best[index]
                np.minimum.at(depth, index[wins], radii[wins] * np.sin(mid[wins]))
            upper = np.minimum(high, radii + slope * speed[owner] * (hi - lo) / 2)
            nearest = np.minimum(abs(lo), abs(hi))
            upper *= np.cos(nearest)
            contenders = upper > best[index] + SKYLINE_TOLERANCE
            if ray_radius is not None:
                # Changes in the winning subdivision must not toggle visibility
                # at millimetre clearances. Resolve only the near-ray band.
                near = (upper >= ray_radius[owner] - SKYLINE_TOLERANCE) & (
                    best[index] <= ray_radius[owner] + SKYLINE_TOLERANCE
                )
                contenders |= near & (upper > best[index] + 0.0001)
            if not np.any(contenders):
                break
            lo, mid, hi = lo[contenders], mid[contenders], hi[contenders]
            lo, hi = np.concatenate((lo, mid)), np.concatenate((mid, hi))
            owner = np.tile(owner[contenders], 2)
        return best.reshape(-1, 2) if sides else best

    def radius(self, radial, starward):
        return float(self.radii(radial[None, :], starward[None, :])[0])


class PolarLola(LolaTerrain):
    """PGDA polar elevations in metres above the 1737.4 km sphere."""

    reference = 1000 * REFERENCE_KM
    outer_radius = 1750000.0
    projections: ClassVar = {
        pole: (
            rasterio.crs.CRS.from_proj4(
                f"+proj=stere +lat_0={90 * pole} +lat_ts={90 * pole} +lon_0=0 +R={1000 * REFERENCE_KM:.0f} +units=m"
            ),
            rasterio.crs.CRS.from_string(f"IAU_2015:{code}"),
        )
        for pole, code in ((-1, 30135), (1, 30130))
    }

    def __init__(self, path):
        with rasterio.open(path) as source:
            self.pole = next(
                (p for p, systems in self.projections.items() if source.crs in systems),
                None,
            )
            if self.pole is None:
                raise ValueError(
                    "Expected lunar polar stereographic (IAU 30130 or 30135)."
                )
            t = source.transform
            adjusted = adjusted_product(source, self.pole)
            if adjusted:
                self.parent_url = POLAR_SOURCES[self.pole]
            if t.a == -t.e == 60 and adjusted:
                self.error_paths = height_error_paths(Path(path), self.pole)
            if t.a <= 0 or t.e >= 0 or t.b or t.d or source.dtypes != ("float32",):
                raise ValueError("expected north-up single-band PGDA float elevation")
            if source.scales != (1,) or source.offsets != (0,):
                raise ValueError("expected unscaled lunar elevations in metres")
            self.height = np.empty(source.shape, dtype=np.float32)
            stripe = source.block_shapes[0][0]
            for start in range(0, source.height, stripe):
                stop = min(start + stripe, source.height)
                self.height[start:stop] = source.read(
                    1, window=((start, stop), (0, source.width)), masked=True
                ).filled(np.nan)
            self.transform = t
            self.sun_step_m = min(30.0, t.a / 2, -t.e / 2)
            pole_name = "north" if self.pole == 1 else "south"
            product = (
                f"Adjusted {pole_name}-polar LOLA" if adjusted else Path(path).name
            )
            self.description = f"{product}, {t.a:g} m pixels, bilinear terrain"
            self.x_edges = (t.c + t.a * (np.arange(source.width) + 0.5)) / (
                2 * self.reference
            )
            self.y_edges = (t.f + t.e * (np.arange(source.height) + 0.5)) / (
                2 * self.reference
            )
        if np.nanmax(self.height) + self.reference >= self.outer_radius:
            raise ValueError("terrain exceeds the adopted outer lunar radius")
        # A block of 32 patches spans 33 nodes on each axis. Reduce the
        # disjoint interiors, then include the last node shared with the next block.
        self.block_size = 32
        peaks = self.height
        for axis in (1, 0):
            last = peaks.shape[axis] - 1
            starts = np.arange(0, last, self.block_size)
            ends = np.minimum(starts + self.block_size, last)
            peaks = np.maximum(
                np.maximum.reduceat(peaks, starts, axis=axis),
                np.take(peaks, ends, axis=axis),
            )
        self.block_peaks = peaks
        self.block_edges = [
            np.append(edges[:: self.block_size], edges[-1])
            for edges in (self.x_edges, self.y_edges)
        ]

    @cached_property
    def angular_slope(self):
        """Maximum height change per radian over the stereographic crop."""
        dx = dy = 0.0
        for start in range(0, len(self.height) - 1, 128):
            block = self.height[start : start + 129].astype(float)
            dx = max(dx, np.nanmax(abs(np.diff(block, axis=1)), initial=0))
            dy = max(dy, np.nanmax(abs(np.diff(block, axis=0)), initial=0))
        scale = 1 + max(abs(self.x_edges)) ** 2 + max(abs(self.y_edges)) ** 2
        return (
            self.reference
            * scale
            * np.hypot(dx / self.transform.a, dy / self.transform.e)
        )

    def slope_bound(self, radial, starward, sweep):
        return self.angular_slope

    def pixel_coordinates(self, points):
        t = self.transform
        denominator = 1 + self.pole * points[..., 2]
        x = (2 * self.reference * points[..., 1] / denominator - t.c) / t.a - 0.5
        y = (
            -self.pole * 2 * self.reference * points[..., 0] / denominator - t.f
        ) / t.e - 0.5
        return y, x

    def crest_errors(self, path, radial, ray, ray_radius):
        """Native-cell radial height error (m) and projection at each attaining crest."""
        depth = np.empty(len(radial))
        rho = self.radii(radial, ray, depth_m=depth, ray_radius=ray_radius)
        radius = np.hypot(rho, depth)
        q = (rho[:, None] * radial + depth[:, None] * ray) / radius[:, None]
        xy = 2 * self.reference * polar_coordinates(q, self.pole)
        with rasterio.open(path) as src:
            t = src.transform
            if (
                src.crs not in self.projections[self.pole]
                or (t.a, t.b, t.d, t.e) != (60, 0, 0, -60)
                or (t.c - self.transform.c) % 60
                or (t.f - self.transform.f) % 60
                or src.dtypes != ("float32",)
                or src.scales != (1,)
                or src.offsets != (0,)
            ):
                raise ValueError(
                    "Expected the matching native 60 m lunar height-error grid."
                )
            heights = np.ma.concatenate(list(src.sample(xy, masked=True))).filled(
                np.nan
            )
            for i, (x, y) in enumerate(xy):
                if not (
                    src.bounds.left <= x < src.bounds.right
                    and src.bounds.bottom < y <= src.bounds.top
                ):
                    heights[i] = np.nan
        return heights, rho / radius

    def display_radii(self, points):
        y, x = self.pixel_coordinates(points)
        height = map_coordinates(
            self.height,
            (y, x),
            order=1,
            output=float,
            mode="constant",
            cval=np.nan,
            prefilter=False,
        )
        rows, cols = self.height.shape
        height[(y >= rows - 1) | (x >= cols - 1)] = np.nan
        return self.reference + height

    def patch(self, points):
        """Radius, upper radius and slope in metres per projected metre."""
        y, x = self.pixel_coordinates(points)
        t = self.transform
        col = np.floor(x).astype(int)
        row = np.floor(y).astype(int)
        rows, cols = self.height.shape
        outside = (col < 0) | (col + 1 >= cols) | (row < 0) | (row + 1 >= rows)
        if np.any(outside):
            raise OutsideLunarWindow(
                "lunar terrain window does not cover the contributing depth meridian"
            )
        a, b, c, d = (
            self.height[row + j, col + i].astype(float)
            for j, i in ((0, 0), (0, 1), (1, 0), (1, 1))
        )
        height, high, dx, dy = interpolate(a, b, c, d, x - col, y - row)
        if not np.all(np.isfinite(high)):
            raise ValueError(
                "contributing depth meridian reaches missing lunar terrain"
            )
        return (
            self.reference + height,
            self.reference + high,
            np.hypot(dx / t.a, dy / t.e),
        )

    def crossings(self, radial, starward, lo, hi, columns, rows, *, split_zero=False):
        """Partition each angular interval at all crossed grid lines in its block."""
        cuts = [lo[:, None], hi[:, None]]
        if split_zero:
            cuts.append(np.zeros_like(lo[:, None]))
        # A grid plane satisfies sign*q_axis - pole*edge*q_z = edge.
        for axis, sign, edges in ((1, 1, columns), (0, -self.pole, rows)):
            a = sign * radial[:, axis, None] - self.pole * edges * radial[:, 2, None]
            b = (
                sign * starward[:, axis, None]
                - self.pole * edges * starward[:, 2, None]
            )
            amplitude = np.hypot(a, b)
            valid = (amplitude > 0) & (abs(edges) <= amplitude)
            phase = np.arctan2(b, a)
            delta = np.arccos(
                np.divide(edges, amplitude, out=np.zeros_like(a), where=valid)
            )
            for root in (phase - delta, phase + delta):
                root = (root + np.pi) % (2 * np.pi) - np.pi
                cuts.append(
                    np.where(
                        valid & (root > lo[:, None]) & (root < hi[:, None]),
                        root,
                        hi[:, None],
                    )
                )
        cuts = np.sort(np.concatenate(cuts, axis=1), axis=1)
        owner, index = np.nonzero(cuts[:, 1:] > cuts[:, :-1])
        return owner, cuts[owner, index], cuts[owner, index + 1]

    def patch_intervals(self, radial, starward, tangent, sides):
        band = np.arccos(tangent / self.outer_radius)
        # Along a unit great circle, |delta q_z| is bounded by the arc length.
        denominator = 1 + self.pole * radial[:, 2] - band
        if np.any(denominator <= 0):
            raise ValueError("depth meridian outside polar terrain")
        speed = 2 * self.reference / denominator
        size = self.block_size
        x, y = self.x_edges, self.y_edges
        owner, lo, hi = self.crossings(
            radial, starward, -band, band, *self.block_edges, split_zero=True
        )
        mid = (lo + hi) / 2
        points = (
            np.cos(mid)[:, None] * radial[owner]
            + np.sin(mid)[:, None] * starward[owner]
        )
        samples = self.patch(points)[0] * np.cos(mid)
        index = 2 * owner + (mid > 0) if sides else owner
        attained = np.repeat(tangent, 2) if sides else tangent.copy()
        np.maximum.at(attained, index, samples)
        xy = polar_coordinates(points, self.pole)
        col = np.searchsorted(x, xy[:, 0], side="right") - 1
        row = np.searchsorted(-y, -xy[:, 1], side="right") - 1
        peaks = self.block_peaks[row // size, col // size]
        nearest = np.minimum(abs(lo), abs(hi))
        upper = (self.reference + peaks.astype(float)) * np.cos(nearest)
        keep = ~np.isfinite(upper) | (upper >= attained[index] - 1e-8)

        def native_edges(edges, indices):
            nodes = (indices[keep, None] // size) * size + np.arange(size + 1)
            return edges[np.minimum(nodes, len(edges) - 1)]

        owner = owner[keep]
        block, lo, hi = self.crossings(
            radial[owner],
            starward[owner],
            lo[keep],
            hi[keep],
            native_edges(x, col),
            native_edges(y, row),
        )
        return owner[block], lo, hi, speed


class CylindricalLola(LolaTerrain):
    """LOLA LDEM global grids, east-positive 0–360 degrees, north first."""

    sun_step_m = 30.0

    def __init__(self, label):
        with rasterio.open(label) as source:
            if source.driver != "PDS" or source.width != 2 * source.height:
                raise ValueError("expected a global cylindrical LOLA PDS label")
            self.scale = source.scales[0]
            self.offset = source.offsets[0]
            if self.scale != 0.5 or self.offset != 1000 * REFERENCE_KM:
                raise ValueError("unsupported LOLA radius encoding")
            self.samples = source.read(1, masked=True)
            if np.ma.getmaskarray(self.samples).any():
                raise ValueError("missing terrain in global reference grid")
        height, width = self.samples.shape
        self.description = (
            f"Global LOLA, {width / 360:g} pixels per degree, bilinear terrain"
        )
        # A common pole value joins every meridian to the nearest ring.
        rings = np.asarray(self.samples)
        self.poles = (rings[0].mean(), rings[-1].mean())
        self.samples = rings
        self.pitch = np.pi / height
        longitude = (np.arange(width) + 0.5) * self.pitch
        self.lon_sin = np.sin(longitude)
        self.lon_cos = np.cos(longitude)
        self.colatitudes = np.r_[0, (np.arange(height) + 0.5) * self.pitch, np.pi]
        self.lat_sin = np.cos(self.colatitudes)
        low = self.offset + self.scale * float(self.samples.min())
        high = self.offset + self.scale * float(self.samples.max())
        self.band = np.arccos(low / high)
        self.outer_radius = high

    @cached_property
    def angular_slopes(self):
        """Bound each latitude strip, including the seam and the two polar caps."""
        rows = self.samples.astype(np.int32)
        dx = np.max(abs(np.diff(rows, axis=1, append=rows[:, :1])), axis=1)
        dx = np.maximum(np.r_[0, dx], np.r_[dx, 0])
        dy = np.r_[
            max(abs(rows[0] - self.poles[0])),
            np.max(abs(np.diff(rows, axis=0)), axis=1),
            max(abs(rows[-1] - self.poles[1])),
        ]
        sine = np.sin(self.colatitudes)
        metric = np.maximum(sine[1], np.minimum(sine[:-1], sine[1:]))
        return self.scale * np.hypot(
            dx / (self.pitch * metric), dy / np.diff(self.colatitudes)
        )

    def slope_bound(self, radial, starward, sweep):
        # A great circle stays at least asin(|normal_z|) from either pole.
        latitude = np.arcsin(np.clip(radial[:, 2], -1, 1))
        limit = np.arccos(np.clip(abs(np.cross(radial, starward)[:, 2]), 0, 1))
        low = np.maximum(-limit, latitude - self.band).min() - sweep
        high = np.minimum(limit, latitude + self.band).max() + sweep
        edges = np.pi / 2 - self.colatitudes
        return self.angular_slopes[(edges[:-1] >= low) & (edges[1:] <= high)].max()

    def patch(self, points):
        """Radius, upper radius and slope in metres per unit-sphere radian."""
        rows, cols = self.samples.shape
        longitude = np.arctan2(points[..., 1], points[..., 0])
        colat = np.arctan2(np.hypot(points[..., 0], points[..., 1]), points[..., 2])
        x = longitude / self.pitch - 0.5
        col = np.floor(x).astype(int)
        left, right = col % cols, (col + 1) % cols
        band = np.clip(
            np.searchsorted(self.colatitudes, colat, side="right") - 1, 0, rows
        )
        lo, hi = self.colatitudes[band], self.colatitudes[band + 1]
        north, south = np.maximum(0, band - 1), np.minimum(band, rows - 1)
        a = np.where(band == 0, self.poles[0], self.samples[north, left])
        b = np.where(band == 0, self.poles[0], self.samples[north, right])
        c = np.where(band == rows, self.poles[1], self.samples[south, left])
        d = np.where(band == rows, self.poles[1], self.samples[south, right])
        h, high, dx, dy = interpolate(a, b, c, d, x - col, (colat - lo) / (hi - lo))
        # In a polar cap the longitude derivative tapers linearly to zero.
        metric = np.maximum(np.sin(self.pitch / 2), np.minimum(np.sin(lo), np.sin(hi)))
        slope = np.hypot(dx / (self.pitch * metric), dy / (hi - lo))
        return (
            self.offset + self.scale * h,
            self.offset + self.scale * high,
            self.scale * slope,
        )

    def patch_intervals(self, radial, starward, tangent, sides):
        cuts = [self.intervals(a, b) for a, b in zip(radial, starward, strict=True)]
        owner = np.repeat(np.arange(len(cuts)), [len(c) - 1 for c in cuts])
        return (
            owner,
            np.concatenate([c[:-1] for c in cuts]),
            np.concatenate([c[1:] for c in cuts]),
            np.ones(len(cuts)),
        )

    def intervals(self, radial, starward):
        # A meridian plane with unit normal n lies at angular distance
        # asin(|n·radial|). Only planes reaching the depth band can contribute.
        a = radial[1] * self.lon_cos - radial[0] * self.lon_sin
        keep = abs(a) <= np.sin(self.band) + 1e-14
        b = starward[1] * self.lon_cos[keep] - starward[0] * self.lon_sin[keep]
        longitude_cuts = (np.arctan2(-a[keep], b) + np.pi / 2) % np.pi - np.pi / 2
        # Latitude edges solve z(beta) = amplitude*cos(beta - phase).
        amplitude = np.hypot(radial[2], starward[2])
        latitude_cuts = []
        if amplitude > 0:
            phase = np.arctan2(starward[2], radial[2])
            levels = self.lat_sin[
                (np.abs(self.lat_sin) <= amplitude)
                & (np.abs(self.lat_sin - radial[2]) <= self.band + 1e-14)
            ]
            delta = np.arccos(levels / amplitude)
            latitude_cuts = (np.r_[phase + delta, phase - delta] + np.pi) % (
                2 * np.pi
            ) - np.pi
        cuts = np.r_[longitude_cuts, latitude_cuts]
        cuts = np.unique(
            np.r_[-self.band, 0, self.band, cuts[np.abs(cuts) < self.band]]
        )
        return cuts
