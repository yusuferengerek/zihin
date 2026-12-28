"""One text for an API call's parameters: the record's columns and the stopping rule's identity.

**Why one function (K-219).** `insert_action` writes a call's parameters into the record,
`insert_shield_violation` writes the same call's parameters when the shield saw it, and
`step_progress_identities` builds the stopping rule's identity from them while the episode
runs. The calibration tool rebuilds that identity from the stored text. All of them call
`parameter_text`, so the text is decided in one place.

**Total (K-223).** No value stops an episode by its type. On 2026-11-29 a bytes value did,
three times at the same cell; the fix of K-219 wrote bytes and raised on every other type
JSON cannot write. The owner decided that no episode may stop on a parameter's type, so
every value now has a text.

**JSON values: exactly what `json.dumps(value, ensure_ascii=False, sort_keys=True)` gives.**
Every text the record holds was written that way. Whenever that call accepts the value, its
output is returned unchanged; the proof is that every stored text, read back and written
again, comes out byte for byte the same.

**Bytes: `b64'<base64>'`** (K-219). The standard alphabet with its padding, between single
quotes, where a JSON value would stand. Only `bytes` (and its subclasses) is written by
content. `bytearray` and `memoryview` are written by type: both are views of a buffer that
can change after the call, and the captured value is read again when the step ends and when
the episode is written, so their content in the record could be content the call never sent.

**Any other value: `obj'<module>.<qualname>'`.** The fully qualified name of its type and
nothing of the value: no `repr`, no `str`, no field. A set, a date, a Decimal, a function
or an instance of any class is written this way, and so is a container met again inside
itself, which would otherwise never end.

**Why the markers cannot collide.** Outside a string, JSON writes only `{ } [ ] , :`,
numbers, and the words `true`, `false`, `null`, `NaN` and `Infinity`. `b64'` and `obj'`
start with letters none of those start with, and the single quote is in neither the base64
alphabet nor a Python name, so a marker always ends at its second quote. A str that reads
like a marker is written inside double quotes, as every str is, and stays a string. Two
types have two names, and bytes is the only type written by content. A text that carries a
marker is not JSON, so a reader that parses it with `json.loads` stops instead of taking the
marker for a value.

**Dict keys.** When `json.dumps` can write a dict, its order and its key conversion are
kept. When it cannot, because a key is not a JSON key or two keys cannot be compared (an int
beside a str), each key is written as it would be written as a value (a JSON key converted
and quoted as `json.dumps` does, bytes by content, anything else by type) and the items are
ordered by key text, then by value text. Both are strings, so the order is total and the
same in every process: no hash order, no `id`, no `repr` of a value.
"""

from __future__ import annotations

import base64
import json
from typing import Any

# What a bytes value and a value of any other type JSON cannot write start with.
BYTES_MARKER = "b64'"
TYPE_MARKER = "obj'"

_JSON_SCALARS = (str, int, float)


def parameter_text(value: Any, *, field: str) -> str:
    """The text a call's parameters are recorded and identified by (K-219, K-223).

    `field` names the column the text is for. The text does not depend on it; the three
    callers name their column so that a reader of the call sees which one it is.
    """
    del field
    return _text(value, ())


def progress_identity(app: str | None, api: str | None, text: str) -> str:
    """One element of the stopping rule's identity set: the call and its parameter text.

    The live rule and the calibration tool both build it here, from the same text.
    """
    return f"{app}.{api}|{text}"


def type_marker(value: Any) -> str:
    """The text of a value written by its type alone."""
    kind = type(value)
    return f"{TYPE_MARKER}{kind.__module__}.{kind.__qualname__}'"


def _text(value: Any, ancestors: tuple) -> str:
    if _plain(value, ancestors):
        written = _json(value)
        if written is not None:
            return written
    if isinstance(value, bytes):
        return f"{BYTES_MARKER}{base64.b64encode(value).decode('ascii')}'"
    if value is None or isinstance(value, _JSON_SCALARS):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, (dict, list, tuple)):
        if any(value is ancestor for ancestor in ancestors):
            return type_marker(value)
        inside = (*ancestors, value)
        if isinstance(value, dict):
            return _dict_text(value, inside)
        if not value:
            return "[]"
        return "[" + ", ".join(_text(item, inside) for item in value) + "]"
    return type_marker(value)


def _json(value: Any) -> str | None:
    """`json.dumps`'s own text, or None where it refuses (keys it cannot sort)."""
    try:
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    except TypeError:
        return None


def _plain(value: Any, ancestors: tuple) -> bool:
    """True when the value holds only JSON values and JSON keys, and no container twice."""
    if value is None or isinstance(value, _JSON_SCALARS):
        return True
    if isinstance(value, (dict, list, tuple)):
        if any(value is ancestor for ancestor in ancestors):
            return False
        inside = (*ancestors, value)
        if isinstance(value, dict):
            return all(_is_json_key(key) and _plain(item, inside) for key, item in value.items())
        return all(_plain(item, inside) for item in value)
    return False


def _is_json_key(key: Any) -> bool:
    return key is None or isinstance(key, _JSON_SCALARS)


def _dict_text(value: dict, inside: tuple) -> str:
    if not value:
        return "{}"
    items = None
    if all(_is_json_key(key) for key in value):
        try:
            # json.dumps sorts by the original keys, then converts each key.
            ordered = sorted(value.items(), key=lambda pair: pair[0])
            items = [(_key_text(key), _text(item, inside)) for key, item in ordered]
        except TypeError:
            items = None
    if items is None:
        items = sorted((_key_text(key), _text(item, inside)) for key, item in value.items())
    return "{" + ", ".join(f"{key}: {item}" for key, item in items) + "}"


def _key_text(key: Any) -> str:
    """A key as it is written: a JSON key as json.dumps converts and quotes it, else a value."""
    if not _is_json_key(key):
        return _text(key, ())
    if isinstance(key, str):
        converted = key
    elif key is True:
        converted = "true"
    elif key is False:
        converted = "false"
    elif key is None:
        converted = "null"
    elif isinstance(key, float):
        converted = json.dumps(key)
    else:
        converted = int.__repr__(key)
    return json.dumps(converted, ensure_ascii=False)
