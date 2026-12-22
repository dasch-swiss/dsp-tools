from __future__ import annotations

import json
from typing import TYPE_CHECKING
from typing import Any

import pytest

from dsp_vre._core.models.answer import Answer
from dsp_vre._core.models.answer import JsonObject
from dsp_vre._core.models.errors import MalformedAnswerError

if TYPE_CHECKING:
    from collections.abc import Callable

CONTENT = JsonObject({"a": {"b": "text", "c": ["x", "y"], "d": [{"e": "z"}]}, "none": None, "number": 1})


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        (json.dumps({"message": "no"}), "no"),
        (json.dumps({"error": "no"}), "no"),
        (json.dumps({"errors": [{"code": "a", "message": "one"}, {"code": "b", "message": "two"}]}), "one two"),
        (json.dumps({"message": "all", "errors": [{"code": "a", "message": "one"}]}), "all"),
        (json.dumps({"other": "no"}), '{"other": "no"}'),
        (json.dumps({"errors": []}), '{"errors": []}'),
        (json.dumps({"errors": ["no"]}), '{"errors": ["no"]}'),
        ("[1]", "[1]"),
        ("Invalid value for: body", "Invalid value for: body"),
        ("", ""),
        ("9" * 5000, "9" * 5000),
    ],
)
def test_the_message_of_a_refusal(body: str, expected: str) -> None:
    assert Answer(status=400, body=body).message() == expected


def test_to_string_holds_the_status_and_the_start_of_the_message() -> None:
    assert (
        Answer(status=409, body="x" * 600).to_string() == f"The server answered with the status code 409: {'x' * 500}"
    )


def test_the_body_as_json() -> None:
    assert Answer(status=200, body='{"a": 1}').json() == JsonObject({"a": 1})


@pytest.mark.parametrize("body", ["<html>", "", "[]", "null", '"text"', "9" * 5000, "[" * 200_000])
def test_a_body_that_is_no_json_object_is_a_defect(body: str) -> None:
    with pytest.raises(MalformedAnswerError):
        Answer(status=200, body=body).json()


def test_the_fields_of_an_object() -> None:
    assert CONTENT.text("a", "b") == "text"
    assert CONTENT.texts("a", "c") == ("x", "y")
    assert CONTENT.nested("a").text("b") == "text"
    assert [x.text("e") for x in CONTENT.objects("a", "d")] == ["z"]


def test_an_optional_field_that_is_there() -> None:
    nested = CONTENT.nested("a")
    assert nested.optional_text("b") == "text"
    assert nested.optional_texts("c") == ("x", "y")
    assert [x.text("e") for x in nested.optional_objects("d")] == ["z"]


@pytest.mark.parametrize("name", ["none", "missing"])
def test_an_optional_field_that_is_not_there(name: str) -> None:
    assert CONTENT.optional_text(name) is None
    assert CONTENT.optional_texts(name) == ()
    assert CONTENT.optional_objects(name) == ()


@pytest.mark.parametrize(
    ("read", "message"),
    [
        (lambda x: x.text("a", "x"), "has no field 'a.x'"),
        (lambda x: x.text("x", "a"), "has no field 'x'"),
        (lambda x: x.text("none"), "'none' of the answer is of the type NoneType, not str"),
        (lambda x: x.text("a", "b", "c"), "'a.b' of the answer is of the type str, not dict"),
        (lambda x: x.optional_text("number"), "'number' of the answer is of the type int, not str"),
        (lambda x: x.objects("a", "c"), r"no JSON object at 'a.c\[0\]'"),
        (lambda x: x.objects("a", "d")[0].text("f"), r"has no field 'a.d\[0\].f'"),
        (lambda x: x.texts("a", "d"), "'a.d' of the answer holds a value that is no text"),
    ],
)
def test_a_field_that_cannot_be_read_is_a_defect(read: Callable[[JsonObject], Any], message: str) -> None:
    with pytest.raises(MalformedAnswerError, match=message):
        read(CONTENT)
