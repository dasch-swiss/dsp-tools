from __future__ import annotations

from typing import TYPE_CHECKING
from typing import Any

import pandas as pd
import regex

from dsp_tools.xmllib.internal.xmllib_warnings import MessageInfo
from dsp_tools.xmllib.internal.xmllib_warnings_util import emit_xmllib_input_info
from dsp_tools.xmllib.internal.xmllib_warnings_util import emit_xmllib_input_warning
from dsp_tools.xmllib.internal.xmllib_warnings_util import raise_xmllib_input_error
from dsp_tools.xmllib.models.geolocation import GeolocationCoordinates

if TYPE_CHECKING:
    from dsp_tools.xmllib.models.provenance import SourceProvenance


def is_nonempty_value_internal(value: Any) -> bool:
    """
    This is a duplicate of value_checkers.is_nonempty_value(), to avoid circular imports.

    Check if a value is not None-like
    or that its string representation contains at least one of the following characters:

    - ``\\p{S}`` = symbols and special characters
    - ``\\p{P}`` = punctuation
    - ``\\w`` = all Unicode letters, numbers, and _

    Args:
        value: value of any type

    Returns:
        True if the value is not None-like and contains at least one of the above-mentioned characters
    """
    if isinstance(value, (tuple, list, set)):
        all_vals = [is_nonempty_value_internal(v) for v in value]
        return all(all_vals)
    if isinstance(value, dict):
        all_vals = []
        for k, v in value.items():
            all_vals.append(is_nonempty_value_internal(k))
            all_vals.append(is_nonempty_value_internal(v))
        return all(all_vals)
    if pd.isna(value):
        return False
    if regex.search(r"[\p{S}\p{P}\w]", str(value), flags=regex.UNICODE):
        return True
    return False


def is_date_internal(value: Any) -> bool:
    """
    Is it a valid dsp-date.

    Args:
        value: value to check

    Returns:
        True if it conforms
    """
    calendar_optional = r"(?:(GREGORIAN|JULIAN|ISLAMIC):)?"
    first_era_optional = r"(?:(CE|BCE|BC|AD):)?"
    second_area_optional = r"(?::(CE|BCE|BC|AD))?"
    date = r"\d{1,4}(?:-\d{1,2}){0,2}"
    date_mandatory = rf"({date})"
    date_optional = rf"(:{date})?"
    full_date_pattern = (
        rf"^{calendar_optional}{first_era_optional}{date_mandatory}{second_area_optional}{date_optional}$"
    )
    found = regex.search(full_date_pattern, str(value))
    if not found:
        return False
    if found.group(1) == "ISLAMIC" and (found.group(2) or found.group(4)):
        # eras are not supported yet for the islamic calendar
        return False
    return True


def check_and_warn_potentially_empty_string(
    *,
    value: Any,
    res_id: str | None,
    expected: str,
    prop_name: str | None = None,
    field: str | None = None,
    provenance: SourceProvenance | None = None,
) -> None:
    """
    If a user str() casts an input before using it in the xmllib we may get `None` values that are not recognised
    as potentially empty.
    This is to be used if the potentially erroneous input is not detectable through any other check.
    For example a color or date value has its specific regex and it is not possible for such a value to slip through.

    Args:
        value: user input
        res_id: Resource ID
        expected: the type of value that is expected
        prop_name: property name if used to check a property
        field: if used to check a non-property field, for example a comment on a value
        provenance: where the value came from in the source data

    Warnings:
        XmllibInputWarning: if it is an empty value or a string only with whitespaces
        XmllibInputInfo: if it is a string containing a string value
            that may be the result of str() casting an empty value
    """
    if not is_nonempty_value_internal(value):
        msg_info = MessageInfo(
            message=f"Your input '{value}' is empty. Please enter a valid {expected}.",
            resource_id=res_id,
            prop_name=prop_name,
            field=field,
            provenance=provenance,
        )
        emit_xmllib_input_warning(msg_info)
    else:
        check_and_warn_if_a_string_contains_a_potentially_empty_value(
            value=value, res_id=res_id, prop_name=prop_name, field=field, provenance=provenance
        )


def check_and_warn_if_a_string_contains_a_potentially_empty_value(
    *,
    value: Any,
    res_id: str | None,
    prop_name: str | None = None,
    field: str | None = None,
    provenance: SourceProvenance | None = None,
) -> None:
    """
    If a user str() casts an input before using it in the xmllib we may get `None` values that are not recognised
    as potentially empty.
    This is to be used if the potentially erroneous input is not detectable through any other check.

    Args:
        value: user input
        res_id: Resource ID
        prop_name: property name if used to check a property
        field: if used to check a non-property field, for example a comment on a value
        provenance: where the value came from in the source data

    Warnings:
        XmllibInputInfo: if it is a string containing a string value
            that may be the result of str() casting an empty value
    """
    empty_val_string = r"^(<NA>|nan|None)$"
    if bool(regex.search(empty_val_string, str(value))):
        type_lookup = {"<NA>": "pd.NA", "nan": "np.nan", "None": "None"}
        msg = (
            f"Your input '{value}' is a string but may be the result of `str({type_lookup[str(value)]})`. "
            f"Please verify that the input is as expected."
        )
        msg_info = MessageInfo(
            message=msg,
            resource_id=res_id,
            prop_name=prop_name,
            field=field,
            provenance=provenance,
        )
        emit_xmllib_input_info(msg_info)


def check_and_inform_about_angular_brackets(
    value: Any,
    res_id: str | None,
    prop_name: str | None = None,
    provenance: SourceProvenance | None = None,
) -> None:
    """
    Checks if a string value contains angular brackets.

    Args:
        value: String value
        res_id: resource id
        prop_name: property name
        provenance: where the value came from in the source data
    """
    if bool(regex.search(r'<([a-zA-Z/"]+|[^\s0-9].*[^\s0-9])>', str(value))):
        msg_info = MessageInfo(
            message=(
                f"Your input '{value}' contains angular brackets. "
                f"Since this is a simpletext, please note that these will not be recognised as formatting "
                f"in the text field, but will be displayed as-is."
            ),
            resource_id=res_id,
            prop_name=prop_name,
            provenance=provenance,
        )
        emit_xmllib_input_info(msg_info)


def check_raise_if_input_value_for_value_order_is_incorrect(
    input_values: Any,
    prop_name: str,
    value_type: str,
    res_id: str,
    provenance: SourceProvenance | None = None,
) -> None:
    """Raises an error if the input for ...multiple() method is not an ordered collection (list or tuple)."""
    if not isinstance(input_values, (list, tuple)):
        msg_str = (
            f"You set the parameter 'add_value_order' to true when using the 'add_{value_type}_multiple()' method. "
            f"This is only possible if the values are in an ordered collection (like a list or a tuple). "
            f"Your input with the type '{type(input_values).__name__}' is not acceptable, because it is unordered."
        )
        msg_info = MessageInfo(message=msg_str, resource_id=res_id, prop_name=prop_name, provenance=provenance)
        raise_xmllib_input_error(msg_info)


def check_raise_if_not_geolocation_coordinates(
    value: Any,
    expected: type[GeolocationCoordinates] = GeolocationCoordinates,
    prop_name: str | None = None,
    res_id: str | None = None,
    provenance: SourceProvenance | None = None,
) -> None:
    """Raises an error if the value is not an instance of the expected coordinates class."""
    if not isinstance(value, expected):
        if expected is GeolocationCoordinates:
            expected_str = "xmllib.GeographicCRS84, xmllib.ProjectedLV95 or xmllib.ProjectedLV03"
        else:
            expected_str = f"xmllib.{expected.__name__}"
        msg_str = f"The coordinates must be given as {expected_str}. Your input: '{value}'"
        raise_xmllib_input_error(
            MessageInfo(message=msg_str, resource_id=res_id, prop_name=prop_name, provenance=provenance)
        )


def check_and_get_if_coordinates_are_nonempty(
    value: Any,
    prop_name: str,
    res_id: str,
    provenance: SourceProvenance | None = None,
) -> bool:
    """
    Returns False if both coordinates are empty.
    Raises an error if the value is not coordinates,
    if one coordinate is empty, but the other is not,
    or if both coordinates are empty, but the elevation is not.
    """
    check_raise_if_not_geolocation_coordinates(value, prop_name=prop_name, res_id=res_id, provenance=provenance)
    ordinates, crs = value.to_tuple()
    (x_name, x), (y_name, y) = ordinates.items()
    x_present, y_present = is_nonempty_value_internal(x), is_nonempty_value_internal(y)
    if x_present == y_present:
        # Same emptiness test as `elevation_to_str_or_none` in `internal/input_converters.py`,
        # which cannot be imported here because input_converters imports checkers. The two must stay equal.
        if not x_present and is_nonempty_value_internal(value.elevation):
            msg_str = (
                f"The elevation is given, but the {x_name} and the {y_name} are empty. "
                f'With crs="{crs.value}", both are required.'
            )
            raise_xmllib_input_error(
                MessageInfo(message=msg_str, resource_id=res_id, prop_name=prop_name, provenance=provenance)
            )
        return x_present
    present, missing = (x_name, y_name) if x_present else (y_name, x_name)
    msg_str = f'The {missing} is empty, but the {present} is not. With crs="{crs.value}", both are required.'
    raise_xmllib_input_error(
        MessageInfo(message=msg_str, resource_id=res_id, prop_name=prop_name, provenance=provenance)
    )
