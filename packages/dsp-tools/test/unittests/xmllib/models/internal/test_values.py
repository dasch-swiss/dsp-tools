import warnings
from typing import Any

import pandas as pd
import pytest
import regex

from dsp_tools.xmllib.internal.exceptions import XmllibInputError
from dsp_tools.xmllib.internal.xmllib_warnings import XmllibInputInfo
from dsp_tools.xmllib.internal.xmllib_warnings import XmllibInputWarning
from dsp_tools.xmllib.models.geolocation import GeographicCRS84
from dsp_tools.xmllib.models.geolocation import ProjectedLV95
from dsp_tools.xmllib.models.internal.geolocation import CoordinateSystem
from dsp_tools.xmllib.models.internal.values import BooleanValue
from dsp_tools.xmllib.models.internal.values import ColorValue
from dsp_tools.xmllib.models.internal.values import DateValue
from dsp_tools.xmllib.models.internal.values import DecimalValue
from dsp_tools.xmllib.models.internal.values import GeolocationValue
from dsp_tools.xmllib.models.internal.values import GeonameValue
from dsp_tools.xmllib.models.internal.values import IntValue
from dsp_tools.xmllib.models.internal.values import LinkValue
from dsp_tools.xmllib.models.internal.values import ListValue
from dsp_tools.xmllib.models.internal.values import Richtext
from dsp_tools.xmllib.models.internal.values import SimpleText
from dsp_tools.xmllib.models.internal.values import TimeValue
from dsp_tools.xmllib.models.internal.values import UriValue
from dsp_tools.xmllib.models.permissions import Permissions


class TestBooleanValue:
    def test_good(self) -> None:
        with warnings.catch_warnings(record=True) as caught_warnings:
            BooleanValue.new(
                "False", ":booleanProp", permissions=Permissions.PUBLIC, resource_id="res_id", comment=None
            )
        assert len(caught_warnings) == 0

    def test_good_comment_is_nan(self) -> None:
        with warnings.catch_warnings(record=True) as caught_warnings:
            val = BooleanValue.new(
                "False",
                ":booleanProp",
                permissions=Permissions.PUBLIC,
                resource_id="res_id",
                comment=pd.NA,  # type: ignore[arg-type]
            )
        assert len(caught_warnings) == 0
        assert val.comment is None

    def test_warns(self) -> None:
        with pytest.warns(XmllibInputWarning):
            BooleanValue.new(
                "other", ":booleanProp", permissions=Permissions.PUBLIC, resource_id="res_id", comment=None
            )

    def test_warns_potentially_empty_comment(self) -> None:
        with pytest.warns(XmllibInputInfo):
            BooleanValue.new(
                True, ":booleanProp", permissions=Permissions.PUBLIC, resource_id="res_id", comment=str(pd.NA)
            )


class TestColorValue:
    def test_good(self) -> None:
        with warnings.catch_warnings(record=True) as caught_warnings:
            ColorValue.new(
                "#FFFFFF", ":colorProp", resource_id="res_id", permissions=Permissions.PUBLIC, comment=None, order=None
            )
        assert len(caught_warnings) == 0

    def test_warns(self) -> None:
        with pytest.warns(XmllibInputWarning):
            ColorValue.new(
                "invalidColor",
                ":colorProp",
                resource_id="res_id",
                permissions=Permissions.PUBLIC,
                comment=None,
                order=None,
            )


class TestDateValue:
    def test_good(self) -> None:
        with warnings.catch_warnings(record=True) as caught_warnings:
            DateValue.new(
                "2023-01-01",
                ":dateProp",
                resource_id="res_id",
                permissions=Permissions.PUBLIC,
                comment=None,
                order=None,
            )
        assert len(caught_warnings) == 0

    def test_warns(self) -> None:
        with pytest.warns(XmllibInputWarning):
            DateValue.new(
                "invalidDate",
                ":dateProp",
                resource_id="res_id",
                permissions=Permissions.PUBLIC,
                comment=None,
                order=None,
            )


class TestDecimalValue:
    def test_good(self) -> None:
        with warnings.catch_warnings(record=True) as caught_warnings:
            DecimalValue.new(
                "3.14", ":decimalProp", resource_id="res_id", permissions=Permissions.PUBLIC, comment=None, order=None
            )
        assert len(caught_warnings) == 0

    def test_warns(self) -> None:
        with pytest.warns(XmllibInputWarning):
            DecimalValue.new(
                "invalidDecimal",
                ":decimalProp",
                resource_id="res_id",
                permissions=Permissions.PUBLIC,
                comment=None,
                order=None,
            )


class TestGeolocationValue:
    def test_good(self) -> None:
        with warnings.catch_warnings(record=True) as caught_warnings:
            val = GeolocationValue.new(
                ProjectedLV95.create_new(easting="2600000", northing=" 1200000.50 "),
                ":geolocationProp",
                resource_id="res_id",
                permissions=Permissions.PUBLIC,
                comment=None,
                order=None,
            )
        assert len(caught_warnings) == 0
        assert val.crs == CoordinateSystem.PROJECTED_LV95
        assert val.ordinates == {"easting": "2600000", "northing": "1200000.50"}
        assert val.value == "LV95 2600000 1200000.50"

    def test_converts_floats_without_exponent(self) -> None:
        val = GeolocationValue.new(
            GeographicCRS84.create_new(longitude=0.00001, latitude=47.37),
            ":geolocationProp",
            resource_id="res_id",
            permissions=Permissions.PUBLIC,
            comment=None,
            order=None,
        )
        assert val.ordinates == {"longitude": "0.00001", "latitude": "47.37"}

    @pytest.mark.parametrize(
        ("elevation", "expected", "expected_key"),
        [
            (" 412.50 ", "412.50", "CRS84 8.55 47.37 412.50"),
            (0.00001, "0.00001", "CRS84 8.55 47.37 0.00001"),
            (0, "0", "CRS84 8.55 47.37 0"),
            (None, None, "CRS84 8.55 47.37"),
        ],
    )
    def test_elevation_is_normalised(self, elevation: Any, expected: str | None, expected_key: str) -> None:
        val = GeolocationValue.new(
            GeographicCRS84.create_new(longitude="8.55", latitude="47.37", elevation=elevation),
            ":geolocationProp",
            resource_id="res_id",
            permissions=Permissions.PUBLIC,
            comment=None,
            order=None,
        )
        assert val.elevation == expected
        assert val.value == expected_key

    def test_warns_if_elevation_out_of_range(self) -> None:
        with pytest.warns(XmllibInputWarning, match=regex.escape("The elevation '9000.01' is outside the valid range")):
            GeolocationValue.new(
                GeographicCRS84.create_new(longitude="8.55", latitude="47.37", elevation="9000.01"),
                ":geolocationProp",
                resource_id="res_id",
                permissions=Permissions.PUBLIC,
                comment=None,
                order=None,
            )

    def test_warns_if_out_of_range(self) -> None:
        with pytest.warns(XmllibInputWarning, match=regex.escape("The latitude '91' is outside the valid range")):
            GeolocationValue.new(
                GeographicCRS84.create_new(longitude="8.55", latitude="91"),
                ":geolocationProp",
                resource_id="res_id",
                permissions=Permissions.PUBLIC,
                comment=None,
                order=None,
            )

    def test_warns_if_not_a_decimal(self) -> None:
        with pytest.warns(XmllibInputWarning, match=regex.escape("The easting 'abc' is not a decimal number")):
            GeolocationValue.new(
                ProjectedLV95.create_new(easting="abc", northing="1200000"),
                ":geolocationProp",
                resource_id="res_id",
                permissions=Permissions.PUBLIC,
                comment=None,
                order=None,
            )


class TestGeonameValue:
    def test_good(self) -> None:
        with warnings.catch_warnings(record=True) as caught_warnings:
            GeonameValue.new(
                "00099", ":geonameProp", resource_id="res_id", permissions=Permissions.PUBLIC, comment=None, order=None
            )
        assert len(caught_warnings) == 0

    def test_warns(self) -> None:
        with pytest.warns(XmllibInputWarning):
            GeonameValue.new(
                "invalidGeoname",
                ":geonameProp",
                resource_id="res_id",
                permissions=Permissions.PUBLIC,
                comment=None,
                order=None,
            )


class TestIntValue:
    def test_good(self) -> None:
        with warnings.catch_warnings(record=True) as caught_warnings:
            IntValue.new(
                "42", ":intProp", resource_id="res_id", permissions=Permissions.PUBLIC, comment=None, order=None
            )
        assert len(caught_warnings) == 0

    def test_warns(self) -> None:
        with pytest.warns(XmllibInputWarning):
            IntValue.new(
                "invalidInt", ":intProp", resource_id="res_id", permissions=Permissions.PUBLIC, comment=None, order=None
            )


class TestLinkValue:
    def test_good(self) -> None:
        with warnings.catch_warnings(record=True) as caught_warnings:
            LinkValue.new(
                "link", ":linkProp", resource_id="res_id", permissions=Permissions.PUBLIC, comment=None, order=None
            )
        assert len(caught_warnings) == 0

    def test_warns(self) -> None:
        with pytest.warns(XmllibInputWarning):
            LinkValue.new(
                None, ":linkProp", resource_id="res_id", permissions=Permissions.PUBLIC, comment=None, order=None
            )


class TestListValue:
    def test_good(self) -> None:
        with warnings.catch_warnings(record=True) as caught_warnings:
            ListValue.new(
                "item1",
                "listName",
                ":listProp",
                resource_id="res_id",
                permissions=Permissions.PUBLIC,
                comment=None,
                order=None,
            )
        assert len(caught_warnings) == 0

    def test_good_with_list_iri_and_none(self) -> None:
        with warnings.catch_warnings(record=True) as caught_warnings:
            ListValue.new(
                "http://rdfh.ch/lists/0121/eDaD2IJrR3-zRF1BZnlglw",
                None,
                ":listProp",
                resource_id="res_id",
                permissions=Permissions.PUBLIC,
                comment=None,
                order=None,
            )
        assert len(caught_warnings) == 0

    def test_warns_false_node(self) -> None:
        with pytest.warns(XmllibInputWarning):
            ListValue.new(
                None,
                "list",
                ":listProp",
                resource_id="res_id",
                permissions=Permissions.PUBLIC,
                comment=None,
                order=None,
            )

    def test_warns_false_list(self) -> None:
        with pytest.warns(XmllibInputWarning):
            ListValue.new(
                "Node",
                None,
                ":listProp",
                resource_id="res_id",
                permissions=Permissions.PUBLIC,
                comment=None,
                order=None,
            )


class TestRichtext:
    def test_good(self) -> None:
        with warnings.catch_warnings(record=True) as caught_warnings:
            Richtext.new(
                "<p>Hello World</p>",
                ":richtextProp",
                resource_id="res_id",
                permissions=Permissions.PUBLIC,
                comment=None,
                order=None,
            )
        assert len(caught_warnings) == 0

    def test_warns(self) -> None:
        with pytest.warns(XmllibInputWarning):
            Richtext.new(
                None, ":richtextProp", resource_id="res_id", permissions=Permissions.PUBLIC, comment=None, order=None
            )

    def test_raises(self) -> None:
        msg = regex.escape(
            "The entered richtext value could not be converted to a valid XML.\n"
            "Original error message: Opening and ending tag mismatch: p line 1 and ignore-this, line 1, column 43\n"
            "Potential line/column numbers are relative to this text: <ignore-this><p> not escaped</ignore-this>"
        )
        with pytest.raises(XmllibInputError, match=msg):
            Richtext.new(
                "<p> not escaped",
                ":richtextProp",
                resource_id="res_id",
                permissions=Permissions.PUBLIC,
                comment=None,
                order=None,
            )


class TestSimpleText:
    def test_good(self) -> None:
        with warnings.catch_warnings(record=True) as caught_warnings:
            SimpleText.new(
                "Hello World",
                ":simpleTextProp",
                resource_id="res_id",
                permissions=Permissions.PUBLIC,
                comment=None,
                order=None,
            )
        assert len(caught_warnings) == 0

    def test_warns(self) -> None:
        with pytest.warns(XmllibInputWarning):
            SimpleText.new(
                None, ":simpleTextProp", resource_id="res_id", permissions=Permissions.PUBLIC, comment=None, order=None
            )


class TestTimeValue:
    def test_good(self) -> None:
        with warnings.catch_warnings(record=True) as caught_warnings:
            TimeValue.new(
                "2009-10-10T12:00:00-05:00",
                ":timeProp",
                resource_id="res_id",
                permissions=Permissions.PUBLIC,
                comment=None,
                order=None,
            )
        assert len(caught_warnings) == 0

    def test_warns(self) -> None:
        with pytest.warns(XmllibInputWarning):
            TimeValue.new(
                "invalidTime",
                ":timeProp",
                resource_id="res_id",
                permissions=Permissions.PUBLIC,
                comment=None,
                order=None,
            )


class TestUriValue:
    def test_good(self) -> None:
        with warnings.catch_warnings(record=True) as caught_warnings:
            UriValue.new(
                "https://example.com",
                ":uriProp",
                resource_id="res_id",
                permissions=Permissions.PUBLIC,
                comment=None,
                order=None,
            )
        assert len(caught_warnings) == 0

    def test_warns(self) -> None:
        with pytest.warns(XmllibInputWarning):
            UriValue.new(
                "invalidUri", ":uriProp", resource_id="res_id", permissions=Permissions.PUBLIC, comment=None, order=None
            )


if __name__ == "__main__":
    pytest.main([__file__])
