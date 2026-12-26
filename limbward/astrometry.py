"""First-order catalogue errors in the local time/height coordinates of the cut."""

from dataclasses import dataclass

import numpy as np
import spiceypy as spice
from astropy import units as u

from .geometry import ephemeris_time, shadow_track, unit
from .shadow import linear_crossing


@dataclass(frozen=True)
class StellarModes:
    """Rows at local times (s), columns in the common catalogue basis.

    Delay (s) and height (m) are correlated shifts of the same ray.
    """

    time: np.ndarray
    delay: np.ndarray
    height: np.ndarray

    def contact_shifts(self, time, clearance, intervals):
        """Linear D/R responses in seconds, preserving clipped and irregular endpoints."""

        def response(root):
            if not (
                time[0] < root < time[-1] and self.time[0] <= root <= self.time[-1]
            ):
                return None
            i = np.searchsorted(time, root)
            step = time[i] - time[i - 1]
            rate = (clearance[i] - clearance[i - 1]) / step
            if rate == 0:
                return None
            delay, height = (
                np.array([np.interp(root, self.time, col) for col in modes.T])
                for modes in (self.delay, self.height)
            )
            # Test the height perturbation over three sigma. A common time
            # translation alone does not move a crossing along the skyline.
            span = max(step, 3 * np.linalg.norm(height / rate))
            if linear_crossing(time, clearance, root, rate, span):
                return -height / rate - delay
            return None

        return [[response(d), response(r)] for d, r in intervals]


@dataclass(frozen=True)
class CatalogueErrors:
    """One five-mode basis shared by all apertures at the propagation epoch."""

    basis: np.ndarray
    east: np.ndarray
    north: np.ndarray
    years: float

    @classmethod
    def from_catalogue(cls, catalogue, epoch):
        """Factor the catalogue covariance in its native mas and mas/year coordinates."""
        if (
            "astrometry_errors" not in catalogue
            and "astrometry_correlations" not in catalogue
        ):
            return None
        errors = np.asarray(catalogue.get("astrometry_errors", ()), dtype=float)
        correlations = np.asarray(
            catalogue.get("astrometry_correlations", ()), dtype=float
        )
        if (
            errors.shape != (5,)
            or correlations.shape != (10,)
            or not (
                np.isfinite(errors).all()
                and (errors >= 0).all()
                and np.isfinite(correlations).all()
            )
        ):
            raise ValueError("supply five finite catalogue errors and ten correlations")
        corr = np.eye(5)
        iu = np.triu_indices(5, 1)
        corr[iu] = corr[iu[::-1]] = correlations
        values, vectors = np.linalg.eigh(corr)
        if values.min() < -1e-10:
            raise ValueError(
                "catalogue correlation matrix must be positive semidefinite"
            )
        # Symmetric square root keeps the mode basis fixed even for repeated eigenvalues.
        basis = errors[:, None] * ((vectors * np.sqrt(values.clip(0))) @ vectors.T)
        ra, dec = np.radians([catalogue["ra_deg"], catalogue["dec_deg"]])
        east = np.array([-np.sin(ra), np.cos(ra), 0])
        north = np.array(
            [-np.cos(ra) * np.sin(dec), -np.sin(ra) * np.sin(dec), np.cos(dec)]
        )
        years = epoch.tcb.jyear - catalogue["epoch_year"]
        return cls(basis, east, north, years)

    def project(
        self, site, centre, star, half_window, pressure_scale=1.0
    ) -> StellarModes | None:
        """Resolve ray displacement into time and height unless the scan stalls or reverses."""
        grid = np.linspace(
            -half_window, half_window, max(3, int(np.ceil(2 * half_window / 10)) + 1)
        )
        times = centre + grid * u.s
        p, ray, et = shadow_track(site, times, star, pressure_scale=pressure_scale)
        radial = unit(p)
        tangent = np.cross(ray, radial)
        dt = (times - times[0]).to_value(u.s)
        velocity = np.gradient(p * 1000, dt, axis=0)
        tangential_speed = np.sum(velocity * tangent, axis=1)
        if np.min(abs(tangential_speed)) < 1 or np.any(
            tangential_speed * tangential_speed[0] <= 0
        ):
            return None

        reception = ephemeris_time(times)
        earth, _ = spice.spkpos("EARTH", reception, "J2000", "NONE", "SSB")
        observer = earth + site.get_gcrs_posvel(times)[0].xyz.to_value(u.km).T
        moon, _ = spice.spkpos("MOON", et, "J2000", "NONE", "SSB")
        lever = np.sum((moon - observer) * ray, axis=1) * 1000 * u.mas.to(u.rad)

        def displacement(axis):
            a = axis @ self.east
            b = axis @ self.north
            parallax = -np.sum(observer * axis, axis=1) / u.au.to(u.km)
            jacobian = np.column_stack((a, b, parallax, self.years * a, self.years * b))
            return lever[:, None] * (jacobian @ self.basis)

        time_modes = displacement(tangent) / tangential_speed[:, None]
        radial_speed = np.sum(velocity * radial, axis=1)
        height_modes = displacement(radial) - radial_speed[:, None] * time_modes
        return StellarModes(grid, time_modes, height_modes)
