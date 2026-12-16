from __future__ import annotations

from decimal import Decimal
from html.entities import html5
from typing import Any

import regex

from dsp_tools.xmllib.internal.checkers import check_and_warn_if_a_string_contains_a_potentially_empty_value
from dsp_tools.xmllib.internal.checkers import is_nonempty_value_internal
from dsp_tools.xmllib.internal.constants import PREDEFINED_XML_ENTITIES
from dsp_tools.xmllib.internal.xmllib_warnings import MessageInfo
from dsp_tools.xmllib.internal.xmllib_warnings_util import emit_xmllib_input_info
from dsp_tools.xmllib.internal.xmllib_warnings_util import emit_xmllib_input_type_mismatch_warning
from dsp_tools.xmllib.internal.xmllib_warnings_util import raise_xmllib_input_error
from dsp_tools.xmllib.models.config_options import ResourceAuthorshipDefault
from dsp_tools.xmllib.models.provenance import SourceProvenance


def check_and_get_corrected_comment(
    comment: Any,
    res_id: str | None,
    prop_name: str | None,
    provenance: SourceProvenance | None = None,
) -> str | None:
    """The input of comments may also be pd.NA or such. In our models we only want a string or None."""
    if is_nonempty_value_internal(comment):
        check_and_warn_if_a_string_contains_a_potentially_empty_value(
            value=comment,
            res_id=res_id,
            prop_name=prop_name,
            field="comment on value",
            provenance=provenance,
        )
        return str(comment)
    return None


def check_and_fix_is_non_empty_string(
    value: Any,
    res_id: str | None = None,
    prop_name: str | None = None,
    value_field: str | None = None,
    expected: str = "non empty string",
    provenance: SourceProvenance | None = None,
) -> str:
    """
    Emits warnings if the string is or looks empty.
    Converts a non-empty input into a string.
    Returns an empty string if the input is empty (eg. pd.NA, None, etc.).

    Args:
        value: input to check
        res_id: resource ID
        prop_name: property name
        value_field: field if it is not a property
        expected: expected type
        provenance: where the value came from in the source data

    Returns:
        The value as string, if it is empty an empty string.
    """
    if is_nonempty_value_internal(value):
        check_and_warn_if_a_string_contains_a_potentially_empty_value(
            value=value,
            res_id=res_id,
            prop_name=prop_name,
            field=value_field,
            provenance=provenance,
        )
        return str(value)
    else:
        emit_xmllib_input_type_mismatch_warning(
            expected_type=expected,
            value=value,
            res_id=res_id,
            prop_name=prop_name,
            value_field=value_field,
            provenance=provenance,
        )
        return ""


def check_and_fix_authorship_input(authorship: Any, res_id: str, value_field: str) -> tuple[str, ...] | None:
    """
    Checks the authorship input and converts it into a sorted, deduplicated tuple of non-empty strings.
    Emits warnings and returns None if the input is empty.

    Args:
        authorship: input authorship collection
        res_id: resource ID
        value_field: field to reference in warnings

    Returns:
        The authors as a sorted tuple, or None if the input is empty.
    """
    if authorship is None:
        return None
    if not is_nonempty_value_internal(authorship):
        emit_xmllib_input_type_mismatch_warning(
            expected_type="list of authorship strings",
            value=authorship,
            res_id=res_id,
            value_field=value_field,
        )
        return None
    fixed_authors = set(check_and_fix_collection_input(authorship, value_field, res_id))
    fixed_authors_list = [
        check_and_fix_is_non_empty_string(
            value=x,
            res_id=res_id,
            value_field=value_field,
        )
        for x in fixed_authors
    ]
    authors = tuple(sorted(fixed_authors_list))
    if len(authors) == 0:
        return None
    return authors


def check_and_fix_default_resource_authorship_input(
    authorship: Any,
) -> tuple[str, ...] | ResourceAuthorshipDefault | None:
    """
    Validates the `apply_default_resource_authorship` input of `XMLRoot.create_new`.

    Accepts `None`, a `ResourceAuthorshipDefault` member, or a collection (list, set, tuple) of author names.
    Raises an error for any other input, most notably the `ResourceAuthorshipDefault` class itself
    (instead of its member), which would otherwise be silently serialised as a bogus author.

    Args:
        authorship: input for `apply_default_resource_authorship`

    Returns:
        `None`, the `ResourceAuthorshipDefault` member, or a sorted, deduplicated tuple of author names.

    Raises:
        XmllibInputError: if the input is not valid
    """
    field = "apply_default_resource_authorship"
    if authorship is None:
        return None
    if isinstance(authorship, ResourceAuthorshipDefault):
        return authorship
    if isinstance(authorship, type) and issubclass(authorship, ResourceAuthorshipDefault):
        msg = (
            f"The '{field}' was set to the enum class 'ResourceAuthorshipDefault' itself. "
            f"Please use its member 'ResourceAuthorshipDefault.PROJECT_DEFAULT' instead, "
            f"or provide a list of author names."
        )
        raise_xmllib_input_error(MessageInfo(message=msg, resource_id="<XMLRoot>", field=field))
    if isinstance(authorship, str):
        return (authorship,)
    if isinstance(authorship, (list, set, tuple)):
        return tuple(authorship)
    msg = (
        f"The '{field}' must be a list of author names, 'ResourceAuthorshipDefault.PROJECT_DEFAULT', or None. "
        f"Your input of the type '{type(authorship).__name__}' is not allowed."
    )
    raise_xmllib_input_error(MessageInfo(message=msg, resource_id="<XMLRoot>", field=field))


def check_and_fix_collection_input(
    value: Any,
    prop_name: str,
    res_id: str,
    provenance: SourceProvenance | None = None,
) -> list[Any]:
    """
    To allow varied input but ensure consistent typing internally, collections are converted.
    If a collection is empty, a warning is emitted for the user.

    Args:
        value: Input value
        prop_name: Property name
        res_id: Resource ID
        provenance: where the value came from in the source data

    Returns:
        The input as a list

    Raises:
        XmllibInputError: if the input is a dictionary
    """
    match value:
        case set() | list() | tuple():
            if len(value) == 0:
                msg_info = MessageInfo(
                    message="The input is empty. Please note that no values will be added to the resource.",
                    resource_id=res_id,
                    prop_name=prop_name,
                    provenance=provenance,
                )
                emit_xmllib_input_info(msg_info)
            return list(value)
        case dict():
            msg_info = MessageInfo(
                message="The input is a dictionary. Only collections (list, set, tuple) are permissible.",
                resource_id=res_id,
                prop_name=prop_name,
                provenance=provenance,
            )
            raise_xmllib_input_error(msg_info)
        case _:
            return [value]


def unescape_reserved_xml_chars(richtext: str) -> str:
    """
    This function unescapes characters that are reserved in an XML.

    Args:
        richtext: Text to be escaped

    Returns:
        Escaped string
    """
    richtext = regex.sub(r"&lt;", "<", richtext or "")
    richtext = regex.sub(r"&gt;", ">", richtext)
    richtext = regex.sub(r"&amp;", "&", richtext)
    return richtext


def numeric_entities(text: str) -> str:
    """
    Make a string suitable to be written to an XML file,
    by replacing all named HTML entities by their decimal numeric counterparts,
    except the ones that are predefined in the XML specification.
    Numeric HTML entities remain untouched.
    Unescaped special characters remain untouched.

    Args:
        text: original text

    Returns:
        text with all named entities replaced

    Examples:
        ```python
        result = xmllib.numeric_entities('&nbsp; &quot;')
        # result == '&#160; &quot;'
        ```
    """
    replacements: dict[str, str] = {}
    for match in regex.findall(r"&[0-9A-Za-z]+;", text):
        if match in PREDEFINED_XML_ENTITIES:
            continue
        char = html5[match[1:]]
        replacements[match] = f"&#{ord(char)};"
    text = regex.sub(
        r"&[0-9A-Za-z]+;",
        lambda x: replacements[x.group()] if x.group() not in PREDEFINED_XML_ENTITIES else x.group(),
        text,
    )
    return text


def check_and_fix_value_order(
    input_order: Any,
    prop_name: str,
    res_id: str | None,
    provenance: SourceProvenance | None = None,
) -> int | None:
    """Check if the value order is correct and convert to an int if it is not none. Else raise an error."""

    def _is_convertable_value(inpt: Any) -> bool:
        match inpt:
            case bool():
                # a bool is a valid 'int' in Python
                return False
            case int():
                return True
            case str():
                return bool(regex.search(r"^\d+$", inpt))
            case _:
                return False

    if input_order is None:
        return None
    if not _is_convertable_value(input_order):
        msg = (
            f"The order must be a valid integer or 'None',"
            f" your input of the type {type(input_order).__name__} is not allowed."
        )
        msg_info = MessageInfo(
            message=msg, resource_id=res_id, prop_name=prop_name, field="order", provenance=provenance
        )
        raise_xmllib_input_error(msg_info)
    else:
        return int(input_order)


def ordinate_to_str(value: Any) -> str:
    """
    Convert an ordinate of a geolocation to the string that is written to the XML.

    Floats are written without an exponent, because the XML schema admits plain decimals only.
    Strings are kept as they are, so that trailing zeroes survive.
    """
    if isinstance(value, float):
        # float() first: a numpy float is a float subclass whose repr is e.g. "np.float64(8.55)"
        return format(Decimal(repr(float(value))), "f")
    if isinstance(value, Decimal):
        return format(value, "f")
    return str(value).strip()


def elevation_to_str_or_none(value: Any) -> str | None:
    """
    Convert the elevation of a geolocation to the string that is written to the XML.
    An empty value (`None`, `""`, `pd.NA`, NaN) is no elevation.
    """
    if not is_nonempty_value_internal(value):
        return None
    return ordinate_to_str(value)
