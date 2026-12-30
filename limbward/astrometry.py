"""First-order catalogue errors in the local time/height coordinates of the cut."""

from dataclasses import dataclass

import numpy as np
import spiceypy as spice
from astropy import units as u

from .clearance import Clearance
from .geometry import ephemeris_time, shadow_track, sky_basis, unit


@dataclass(frozen=True)
class StellarModes:
    """Rows at local times (s), columns in the common catalogue basis.

    Delay (s) and height (m) are correlated shifts of the same ray.
    """

    time: np.ndarray
    delay: np.ndarray
    height: np.ndarray

    def contact_shifts(self, curve: Clearance):
        """Linear timing responses (s) in endpoint order, including unavailable values."""
        result = [None] * curve.endpoints.size
        for index in curve.contacts:
            root, rate = curve.endpoints[index], curve.rates[index]
            if rate is None or not self.time[0] <= root <= self.time[-1]:
                continue
            i = curve.time.searchsorted(root)
            step = curve.time[i] - curve.time[i - 1]
            delay, height = (
                np.array([np.interp(root, self.time, col) for col in modes.T])
                for modes in (self.delay, self.height)
            )
            # Test the height perturbation over three sigma. A common time
            # translation alone does not move a crossing along the skyline.
            span = max(step, 3 * np.linalg.norm(height / rate))
            if curve.linear_crossing(index, span):
                result[index] = -height / rate - delay
        return result


def covariance_basis(errors, correlations):
    """Five correlated astrometric modes in the input units, upper triangle in row order."""
    errors = np.asarray(errors, dtype=float)
    correlations = np.asarray(correlations, dtype=float)
    if (
        errors.shape != (5,)
        or correlations.shape != (10,)
        or not (
            np.isfinite(errors).all()
            and (errors >= 0).all()
            and np.isfinite(correlations).all()
            and (np.abs(correlations) <= 1).all()
        )
    ):
        raise ValueError("supply five finite catalogue errors and ten correlations")
    corr = np.eye(5)
    iu = np.triu_indices(5, 1)
    corr[iu] = corr[iu[::-1]] = correlations
    values, vectors = np.linalg.eigh(corr)
    if values.min() < -1e-10:
        raise ValueError("catalogue correlation matrix must be positive semidefinite")
    # Symmetric square root keeps the mode basis fixed even for repeated eigenvalues.
    return errors[:, None] * ((vectors * np.sqrt(values.clip(0))) @ vectors.T)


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
        basis = covariance_basis(
            catalogue.get("astrometry_errors", ()),
            catalogue.get("astrometry_correlations", ()),
        )
        _, east, north = sky_basis(
            *np.radians([catalogue["ra_deg"], catalogue["dec_deg"]])
        )
        return cls(basis, east, north, epoch.tcb.jyear - catalogue["epoch_year"])

    def angular_modes(self, axis, observer):
        """Signed angular response (rad) along each axis for barycentric observers in au."""
        a, b = axis @ self.east, axis @ self.north
        parallax = -(a * (observer @ self.east) + b * (observer @ self.north))
        jacobian = np.stack((a, b, parallax, self.years * a, self.years * b), axis=-1)
        return (jacobian @ self.basis) * u.mas.to(u.rad)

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
        lever = np.sum((moon - observer) * ray, axis=1)[:, None] * 1000
        observer /= u.au.to(u.km)
        time_modes = (
            lever * self.angular_modes(tangent, observer) / tangential_speed[:, None]
        )
        radial_speed = np.sum(velocity * radial, axis=1)
        height_modes = (
            lever * self.angular_modes(radial, observer)
            - radial_speed[:, None] * time_modes
        )
        return StellarModes(grid, time_modes, height_modes)
