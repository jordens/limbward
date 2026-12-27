"""IERS values used to interpolate Earth orientation during a graze."""

import numpy as np
from astropy import units as u
from astropy.time import Time
from astropy.utils import iers

# Keep IERS column names and native units for lossless Astropy round trips.
_FIELDS = {"UT1_UTC": u.s, "PM_x": u.arcsec, "PM_y": u.arcsec}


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


def orientation_rows(epoch):
    """Include the interpolation brackets on both sides of UTC midnight."""
    table = iers.earth_orientation_table.get()
    day = int(Time(epoch).utc.mjd)
    days = table["MJD"].value
    window = table[(days >= day - 1) & (days <= day + 2)]
    rows = {
        "MJD": window["MJD"].value.astype(int).tolist(),
        "UT1Flag": window["UT1Flag"].tolist(),
        "PolPMFlag": window["PolPMFlag"].tolist(),
    }
    for field, unit in _FIELDS.items():
        # A browser saves either signed zero as the JSON integer 0.
        rows[field] = [v or 0 for v in window[field].to_value(unit).tolist()]
        rows["e_" + field] = [
            daily_orientation_error(table, date, field, unit) for date in rows["MJD"]
        ]
    return rows


def saved_orientation(rows):
    """A fixed IERS table never refreshes a historical forecast."""
    table = iers.IERS_A()
    table["MJD"] = np.asarray(rows["MJD"], dtype=float) * u.day
    if len(table) < 2 or not np.all(np.diff(table["MJD"].value) == 1):
        raise ValueError("The saved Earth orientation days are incomplete.")
    for flag in ("UT1Flag", "PolPMFlag"):
        table[flag] = rows[flag]
    for field, unit in _FIELDS.items():
        table[field] = np.asarray(rows[field], dtype=float) * unit
        table["e_" + field] = np.asarray(rows["e_" + field], dtype=float) * unit
    return table
