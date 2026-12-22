"""
The answer of the server to one request.

An answer that the package cannot read is always the defect `MalformedAnswerError`, never a `KeyError`.
Thus a primitive reads a field only with `JsonObject`.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from http import HTTPStatus
from typing import Any

from dsp_vre._core.models.errors import MalformedAnswerError


@dataclass(frozen=True)
class JsonObject:
    """
    A JSON object of an answer. `path` is its place in the answer, for a message.

    `names` is the path from this object to a field.
    A field that is missing or has the wrong type raises `MalformedAnswerError`.
    An `optional_` method accepts a field that is missing or `null`.
    """

    content: dict[str, Any]
    path: str = ""

    def text(self, *names: str) -> str:
        return self._typed(str, *names)

    def optional_text(self, name: str) -> str | None:
        return None if self.content.get(name) is None else self.text(name)

    def texts(self, *names: str) -> tuple[str, ...]:
        items = self._typed(list, *names)
        if not all(isinstance(x, str) for x in items):
            raise MalformedAnswerError(f"The field '{self._path(*names)}' of the answer holds a value that is no text.")
        return tuple(items)

    def optional_texts(self, name: str) -> tuple[str, ...]:
        return () if self.content.get(name) is None else self.texts(name)

    def nested(self, *names: str) -> JsonObject:
        found = self
        for name in names:
            found = JsonObject(found._typed(dict, name), found._path(name))
        return found

    def objects(self, *names: str) -> tuple[JsonObject, ...]:
        items = self._typed(list, *names)
        return tuple(_json_object(x, f"{self._path(*names)}[{number}]") for number, x in enumerate(items))

    def optional_objects(self, name: str) -> tuple[JsonObject, ...]:
        return () if self.content.get(name) is None else self.objects(name)

    def _typed[T](self, expected: type[T], *names: str) -> T:
        *parents, name = names
        parent = self.nested(*parents)
        if name not in parent.content:
            raise MalformedAnswerError(f"The answer of the server has no field '{parent._path(name)}'.")
        value = parent.content[name]
        if not isinstance(value, expected):
            raise MalformedAnswerError(
                f"The field '{parent._path(name)}' of the answer is of the type {type(value).__name__}, "
                f"not {expected.__name__}."
            )
        return value

    def _path(self, *names: str) -> str:
        return ".".join([*([self.path] if self.path else []), *names])


def _json_object(value: object, path: str) -> JsonObject:
    if not isinstance(value, dict):
        raise MalformedAnswerError(f"The answer of the server is no JSON object at '{path}'.")
    return JsonObject(value, path)


# `json.loads` also raises a plain ValueError for a very long number, and a RecursionError for very deep nesting
UNREADABLE_JSON = (ValueError, RecursionError)


@dataclass(frozen=True, kw_only=True)
class Answer:
    """The status code and the body of an answer."""

    status: int
    body: str

    @property
    def ok(self) -> bool:
        return HTTPStatus.OK <= self.status < HTTPStatus.MULTIPLE_CHOICES

    def json(self) -> JsonObject:
        """
        The body as a JSON object.

        Raises:
            MalformedAnswerError: The body is not a JSON object.
        """
        try:
            content = json.loads(self.body)
        except UNREADABLE_JSON as error:
            raise MalformedAnswerError(f"The answer of the server is not JSON: {self.body[:200]}") from error
        if not isinstance(content, dict):
            raise MalformedAnswerError(f"The answer of the server is no JSON object: {self.body[:200]}")
        return JsonObject(content)

    def message(self) -> str:
        """The message of the server for a refusal. The whole body, if the body has no message."""
        try:
            content = json.loads(self.body)
        except UNREADABLE_JSON:
            return self.body
        if not isinstance(content, dict):
            return self.body
        for name in ("message", "error"):
            if isinstance(content.get(name), str):
                return str(content[name])
        errors = content.get("errors")
        messages = (
            [x["message"] for x in errors if isinstance(x, dict) and isinstance(x.get("message"), str)]
            if isinstance(errors, list)
            else []
        )
        return " ".join(messages) or self.body

    def to_string(self) -> str:
        """The status code and the start of the message, for the message of a defect."""
        return f"The server answered with the status code {self.status}: {self.message()[:500]}"
