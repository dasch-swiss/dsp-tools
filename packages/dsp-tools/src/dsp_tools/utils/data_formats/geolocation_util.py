"""
The checking of geolocation values against their CRS.
"""

from __future__ import annotations

from collections.abc import Mapping
from decimal import Decimal

import regex

from dsp_tools.utils.geolocation_constants import ALL_CRS
from dsp_tools.utils.geolocation_constants import CRS_BY_CODE
from dsp_tools.utils.geolocation_constants import ELEVATION_MAX
from dsp_tools.utils.geolocation_constants import ELEVATION_MIN
from dsp_tools.utils.geolocation_constants import ELEVATION_NAME
from dsp_tools.utils.geolocation_constants import Crs

# The same form the XML schema admits: a plain decimal, no exponent, no thousands separator.
DECIMAL_ORDINATE_PATTERN = regex.compile(r"^[+-]?[0-9]+(\.[0-9]+)?$")


def get_geolocation_problem(crs_code: str, ordinates: Mapping[str, str], elevation: str | None = None) -> str | None:
    """
    Check a CRS code, its named ordinates and an optional elevation, and describe the first problem found.

    Returns a message rather than a bool because an author needs to know which of several things is wrong:
    an unsupported CRS, ordinates that do not belong to the CRS, a missing ordinate, or one out of range.
    The elevation is checked last, so a problem with the CRS or the horizontal ordinates is reported alone.

    Args:
        crs_code: the CRS code
        ordinates: the ordinates, keyed by their names, e.g. `{"easting": "2600000", "northing": "1200000"}`
        elevation: the optional elevation in metres above mean sea level, e.g. `"412.5"`

    Returns:
        a message naming the problem, or None if the value is valid
    """
    if not (crs := CRS_BY_CODE.get(crs_code)):
        supported = ", ".join(f"'{x.code}'" for x in ALL_CRS)
        return f"Unsupported coordinate reference system '{crs_code}'. Supported are: {supported}."
    if pair_problem := _get_pair_problem(crs, ordinates):
        return pair_problem
    if x_problem := _get_ordinate_problem(crs, crs.x_name, ordinates[crs.x_name], crs.x_min, crs.x_max):
        return x_problem
    if y_problem := _get_ordinate_problem(crs, crs.y_name, ordinates[crs.y_name], crs.y_min, crs.y_max):
        return y_problem
    if elevation is not None:
        return _get_elevation_problem(elevation)
    return None


def _get_pair_problem(crs: Crs, ordinates: Mapping[str, str]) -> str | None:
    expected = (crs.x_name, crs.y_name)
    if foreign := [name for name in ordinates if name not in expected]:
        found = " and ".join(f"'{name}'" for name in foreign)
        msg = f"Given crs=\"{crs.code}\", expected the attributes '{crs.x_name}' and '{crs.y_name}'. Found {found}"
        if foreign_kinds := {x.kind for x in ALL_CRS if set(foreign) <= {x.x_name, x.y_name}} - {crs.kind}:
            belong = "belongs" if len(foreign) == 1 else "belong"
            msg += f", which {belong} to a {foreign_kinds.pop()} CRS"
        return msg + "."
    if missing := [name for name in expected if name not in ordinates]:
        missing_str = "both are missing" if len(missing) == 2 else f"'{missing[0]}' is missing"
        return (
            f"Given crs=\"{crs.code}\", expected both '{crs.x_name}' and '{crs.y_name}'. "
            f"{missing_str[0].upper()}{missing_str[1:]}."
        )
    return None


def _get_ordinate_problem(crs: Crs, name: str, ordinate: str, minimum: Decimal, maximum: Decimal) -> str | None:
    if not DECIMAL_ORDINATE_PATTERN.match(ordinate.strip()):
        return f"The {name} '{ordinate}' is not a decimal number, e.g. '8.55'."
    value = Decimal(ordinate.strip())
    if not minimum <= value <= maximum:
        return f"The {name} '{ordinate}' is outside the valid range for {crs.label}: {minimum} to {maximum} inclusive."
    return None


def _get_elevation_problem(elevation: str) -> str | None:
    if not DECIMAL_ORDINATE_PATTERN.match(elevation.strip()):
        return f"The {ELEVATION_NAME} '{elevation}' is not a decimal number, e.g. '412.5'."
    if not ELEVATION_MIN <= Decimal(elevation.strip()) <= ELEVATION_MAX:
        return (
            f"The {ELEVATION_NAME} '{elevation}' is outside the valid range: "
            f"{ELEVATION_MIN} to {ELEVATION_MAX} metres inclusive."
        )
    return None


def compose_geolocation_literal(crs_code: str, ordinates: Mapping[str, str], elevation: str | None = None) -> str:
    """
    Compose the stored literal from a CRS code and its named ordinates.

    This is the only place that knows the literal's form: the CRS IRI, then a WKT point with X first,
    and the elevation as the third coordinate of a `POINT Z`.
    The ordinates and the elevation are inserted verbatim, so that their precision is preserved.
    The input must be valid according to `get_geolocation_problem`.

    Args:
        crs_code: the CRS code
        ordinates: the ordinates, keyed by their names, e.g. `{"longitude": "8.55", "latitude": "47.37"}`
        elevation: the optional elevation in metres above mean sea level

    Returns:
        the CRS-prefixed literal, e.g. `<http://www.opengis.net/def/crs/OGC/1.3/CRS84> POINT(8.55 47.37)`,
        or with an elevation `<http://www.opengis.net/def/crs/OGC/1.3/CRS84> POINT Z (8.55 47.37 412.5)`
    """
    crs = CRS_BY_CODE[crs_code]
    x, y = ordinates[crs.x_name].strip(), ordinates[crs.y_name].strip()
    if elevation is not None:
        return f"<{crs.iri}> POINT Z ({x} {y} {elevation.strip()})"
    return f"<{crs.iri}> POINT({x} {y})"
