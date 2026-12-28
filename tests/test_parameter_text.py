"""One text for a call's parameters: the record, the stopping rule and the calibration tool (K-219).

On 2026-11-29 a model passed a bytes value as an API parameter, the stopping rule's
`json.dumps` raised, and slice 2 stopped at the same cell three times. These tests pin
the fix: a JSON value is written exactly as before, a bytes value has one text that no
string can share, anything else raises with its type and place, and the three places that
write or rebuild the text agree.
"""

from __future__ import annotations

import ast
import datetime
import decimal
import enum
import json
import os
import pathlib
import random
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

from zihin.parameter_text import (
    BYTES_MARKER,
    TYPE_MARKER,
    parameter_text,
    progress_identity,
)
from zihin.records import (
    MEASUREMENT_DEFINING_PATHS,
    insert_action,
    insert_episode,
    insert_run_manifest,
    insert_shield_violation,
    insert_step,
    open_database,
)

REPOSITORY = Path(__file__).resolve().parents[1]
FIELD = "raw_parameters"


def _json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


# --- JSON values: exactly what json.dumps gives -------------------------------------

BATTERY = [
    {},
    [],
    {"b": 1, "a": 'ç ğ ı ö ş ü İ 日本   \x00 \t "q" \\'},
    {"nested": {"z": [1, 2.5, None, True, False], "a": {"k": "v"}}},
    {2: "int key", 10: "another"},
    {2.5: "float key", float("nan"): "nan key"},
    {True: "bool key", False: "the other"},
    {None: "null key"},
    {"tuple": (1, "two", (3,))},
    {"floats": [0.1, 1e300, -0.0, float("nan"), float("inf"), float("-inf")]},
    {"big": 10**40, "neg": -7},
    "a bare string",
    12,
    None,
    [{"b": 2, "a": 1}, {"d": [], "c": {}}],
]


@pytest.mark.parametrize("value", BATTERY, ids=range(len(BATTERY)))
def test_a_json_value_is_written_exactly_as_json_dumps_writes_it(value):
    assert parameter_text(value, field=FIELD) == _json(value)


def test_keys_json_dumps_cannot_sort_are_ordered_by_their_text():
    """json.dumps refuses an int key beside a str key; the text orders them by key text (K-223)."""
    with pytest.raises(TypeError):
        _json({1: "a", "b": 2})
    assert parameter_text({"b": 2, 1: "a"}, field=FIELD) == '{"1": "a", "b": 2}'
    assert parameter_text({1: "a", "b": 2}, field=FIELD) == '{"1": "a", "b": 2}'
    # Equal key texts are ordered by the value's text.
    assert parameter_text({"1": "b", 1: "a"}, field=FIELD) == '{"1": "a", "1": "b"}'


def test_keys_beside_bytes_are_converted_as_json_dumps_converts_them():
    value = {2: b"\x01", 10: "x"}
    plain = {2: "@", 10: "x"}
    assert parameter_text(value, field=FIELD) == _json(plain).replace('"@"', "b64'AQ=='")
    value = {True: b"\x01", False: "x"}
    assert parameter_text(value, field=FIELD) == '{"false": "x", "true": b64\'AQ==\'}'


def _random_json(rng: random.Random, depth: int = 0):
    kinds = ["str", "int", "float", "bool", "none"] + (["dict", "list"] if depth < 4 else [])
    kind = rng.choice(kinds)
    if kind == "str":
        return "".join(rng.choice("abc ç日\"\\\n/'b64") for _ in range(rng.randint(0, 8)))
    if kind == "int":
        return rng.randint(-(10**12), 10**12)
    if kind == "float":
        return rng.uniform(-1e6, 1e6)
    if kind == "bool":
        return rng.random() < 0.5
    if kind == "none":
        return None
    if kind == "dict":
        return {
            "".join(rng.choice("abcxyz") for _ in range(rng.randint(1, 4))): _random_json(
                rng, depth + 1
            )
            for _ in range(rng.randint(0, 5))
        }
    return [_random_json(rng, depth + 1) for _ in range(rng.randint(0, 5))]


def test_three_thousand_random_json_values_are_written_as_json_dumps_writes_them():
    rng = random.Random(20261130)
    for _ in range(3000):
        value = {"p": _random_json(rng)}
        assert parameter_text(value, field=FIELD) == _json(value)


# --- bytes ------------------------------------------------------------------------


def test_a_bytes_value_has_one_canonical_text():
    assert parameter_text(b"\x00\xff", field=FIELD) == "b64'AP8='"
    assert parameter_text({"file": b"hello"}, field=FIELD) == "{\"file\": b64'aGVsbG8='}"
    assert parameter_text({"file": b""}, field=FIELD) == "{\"file\": b64''}"


def test_bytes_nested_in_a_dict_and_a_list_keep_the_json_layout_around_them():
    value = {"z": [b"\x01", 2, {"y": b"\x02", "x": "ç"}], "a": {"k": None}}
    assert parameter_text(value, field=FIELD) == (
        '{"a": {"k": null}, "z": [b64\'AQ==\', 2, {"x": "ç", "y": b64\'Ag==\'}]}'
    )
    # Every part that holds no bytes is json.dumps's own text.
    assert parameter_text(value, field=FIELD).startswith(_json({"a": {"k": None}})[:-1])


def test_a_string_that_reads_like_the_marker_stays_a_string():
    looks = {"file": "b64'AA=='"}
    real = {"file": b"\x00"}
    assert parameter_text(looks, field=FIELD) == _json(looks)
    assert parameter_text(real, field=FIELD) != parameter_text(looks, field=FIELD)
    assert json.loads(parameter_text(looks, field=FIELD)) == looks


def test_no_string_and_no_bytes_share_a_text():
    """Injective over bytes and the strings a model could make from the same bytes."""
    rng = random.Random(7)
    seen: dict[str, object] = {}
    for _ in range(2000):
        raw = bytes(rng.randrange(256) for _ in range(rng.randint(0, 6)))
        encoded = parameter_text({"p": raw}, field=FIELD)[len('{"p": ') : -1]
        candidates = [
            raw,
            raw.decode("latin-1"),
            raw.hex(),
            encoded,
            BYTES_MARKER + encoded[len(BYTES_MARKER) :],
        ]
        for candidate in candidates:
            text = parameter_text({"p": candidate}, field=FIELD)
            owner = seen.setdefault(text, candidate)
            assert owner == candidate and type(owner) is type(candidate), (text, owner, candidate)


def test_a_text_that_carries_bytes_is_not_json():
    with pytest.raises(json.JSONDecodeError):
        json.loads(parameter_text({"file": b"x"}, field=FIELD))


# --- every other value: its type, nothing of the value (K-223) -----------------------


class Colour(enum.Enum):
    RED = "red"


class Opaque:
    def __init__(self, secret: str) -> None:
        self.secret = secret


def _function():
    return None


NAMED = [
    ({1, 2}, "builtins.set"),
    (frozenset({"a"}), "builtins.frozenset"),
    (datetime.date(2026, 11, 30), "datetime.date"),
    (datetime.datetime(2026, 11, 30, 12, 0), "datetime.datetime"),
    (datetime.time(12, 0), "datetime.time"),
    (decimal.Decimal("1.10"), "decimal.Decimal"),
    (complex(1, 2), "builtins.complex"),
    (bytearray(b"x"), "builtins.bytearray"),
    (memoryview(b"x"), "builtins.memoryview"),
    (pathlib.PurePosixPath("/a/b"), "pathlib.PurePosixPath"),
    (object(), "builtins.object"),
    (Colour.RED, f"{__name__}.Colour"),
    (Opaque("hunter2"), f"{__name__}.Opaque"),
    (_function, "builtins.function"),
]


@pytest.mark.parametrize("value, name", NAMED, ids=[name for _, name in NAMED])
def test_a_value_json_cannot_write_is_written_by_its_type_alone(value, name):
    assert parameter_text(value, field=FIELD) == f"{TYPE_MARKER}{name}'"
    assert parameter_text({"p": value}, field=FIELD) == f'{{"p": {TYPE_MARKER}{name}\'}}'


def test_nothing_of_the_value_reaches_the_text():
    text = parameter_text(
        {"a": Opaque("hunter2"), "b": {"set": {"hunter2"}}, "c": [decimal.Decimal("31.7")]},
        field=FIELD,
    )
    assert "hunter2" not in text and "31.7" not in text
    assert parameter_text({"x": {1, 2, 3}}, field=FIELD) == parameter_text({"x": {9}}, field=FIELD)


def test_markers_nested_in_dicts_and_lists_keep_the_layout():
    value = {"z": [{3}, 2, {"y": b"\x02", "x": datetime.date(2026, 1, 1)}], "a": {"k": None}}
    assert parameter_text(value, field=FIELD) == (
        '{"a": {"k": null}, "z": [obj\'builtins.set\', 2, '
        "{\"x\": obj'datetime.date', \"y\": b64'Ag=='}]}"
    )


def test_no_marker_shares_a_text_with_a_string_bytes_or_another_type():
    texts = {}
    candidates = [
        ("set", {1}),
        ("frozenset", frozenset({1})),
        ("bytes", b"builtins.set"),
        ("string like the marker", "obj'builtins.set'"),
        ("string like the name", "builtins.set"),
        ("bytearray", bytearray(b"builtins.set")),
        ("string like the bytes marker", "b64'YnVpbHRpbnMuc2V0'"),
    ]
    for label, value in candidates:
        text = parameter_text({"p": value}, field=FIELD)
        assert text not in texts, (label, texts.get(text))
        texts[text] = label
    assert json.loads(parameter_text({"p": "obj'builtins.set'"}, field=FIELD)) == {
        "p": "obj'builtins.set'"
    }
    with pytest.raises(json.JSONDecodeError):
        json.loads(parameter_text({"p": {1}}, field=FIELD))


def test_keys_json_cannot_write_are_written_as_values_and_ordered_by_text():
    value = {b"\x01": 1, frozenset({2}): 2, "a": 3, 7: 4}
    assert parameter_text(value, field=FIELD) == (
        "{\"7\": 4, \"a\": 3, b64'AQ==': 1, obj'builtins.frozenset': 2}"
    )
    reordered = {7: 4, frozenset({2}): 2, "a": 3, b"\x01": 1}
    assert parameter_text(reordered, field=FIELD) == parameter_text(value, field=FIELD)


def test_a_value_that_contains_itself_is_written_by_its_type_where_it_returns():
    looped: dict = {"n": 1}
    looped["self"] = looped
    listed: list = [1]
    listed.append(listed)
    assert parameter_text(looped, field=FIELD) == '{"n": 1, "self": obj\'builtins.dict\'}'
    assert parameter_text(listed, field=FIELD) == "[1, obj'builtins.list']"


DETERMINISM = """
import datetime, decimal, json, sys
sys.path.insert(0, sys.argv[1])
from zihin.parameter_text import parameter_text
values = [
    {"tags": {"z", "a", "m", "q"}, "when": datetime.date(2026, 1, 1)},
    {frozenset({"x", "y"}): 1, b"k": 2, "s": {3, 1, 2}, 4: decimal.Decimal("2.5")},
    {"z": [b"\\x00", {"y": {"p", "q", "r"}}], "a": None},
    {1: "a", "b": [{"c", "d"}, 2.5]},
]
print(json.dumps([parameter_text(value, field="raw_parameters") for value in values]))
"""


def test_the_text_is_the_same_in_two_processes_with_different_hash_seeds():
    outputs = []
    for seed in ("1", "4242"):
        done = subprocess.run(
            [sys.executable, "-c", DETERMINISM, str(REPOSITORY / "src")],
            env={**os.environ, "PYTHONHASHSEED": seed},
            capture_output=True,
            text=True,
            check=True,
        )
        outputs.append(done.stdout)
    assert outputs[0] == outputs[1]
    assert "obj'builtins.set'" in outputs[0]


def test_no_value_stops_the_text():
    """No episode stops on a parameter's type (K-223)."""
    for value, _ in NAMED:
        parameter_text(
            {"p": value, "q": [value], value if _hashable(value) else "k": 1}, field=FIELD
        )


def _hashable(value) -> bool:
    try:
        hash(value)
    except TypeError:
        return False
    return True


# --- one text in every place -------------------------------------------------------


def _manifest(run_id: str) -> dict:
    return {
        "run_id": run_id,
        "created_at": "uptime:1.0",
        "model_tag": "m",
        "num_ctx_requested": 32768,
        "num_ctx_effective": 32768,
        "context_verified": 1,
        "kv_cache_type": "q8_0",
        "flash_attention": 1,
        "temperature": 0.2,
        "base_seed": 123,
        "keep_alive": "5m0s",
        "no_progress_limit": 40,
        "max_output_tokens": 4000,
        "max_prompt_characters": 50000,
        "model_server_env": {"OLLAMA_CONTEXT_LENGTH": "32768"},
        "appworld_version": "0.2.0.dev0",
        "appworld_commit": "a072b7a",
        "code_commit": "deadbeef",
        "instruction_file_digest": "0" * 64,
        "os_environment": "Linux / 3.11",
        "shield_mode": "shadow",
        "shield_config_digest": "a" * 64,
    }


BYTES_CALL = {
    "url": "http://localhost:9000/file_system/file",
    "method": "post",
    "data": {"file_path": "/a.bin", "content": b"\x89PNG\r\n", "meta": {"parts": [b"\x00", 1]}},
}


def _recorded(tmp_path: Path):
    """A step with a bytes call, written the way `record_episode` writes it."""
    from zihin.recording_agent import _action_rows, step_progress_identities

    step = {"actions": [BYTES_CALL]}
    connection = open_database(tmp_path / "record.sqlite")
    run_id = "kal-t_1-32b"
    with connection:
        insert_run_manifest(connection, **_manifest(run_id))
        episode_id = insert_episode(
            connection,
            run_id=run_id,
            task_id="t_1",
            split="train",
            condition="baseline",
            model_ref="m",
            seed=1,
            sequence_in_run=1,
            model_load_state="cold",
            step_ceiling=20,
            started_at="uptime:1.0",
        )
        step_id = insert_step(
            connection,
            episode_id=episode_id,
            step_index=1,
            instruction_digest="0" * 64,
            generated_code="apis.file_system.file(...)",
        )
        for index, row in enumerate(_action_rows(step), 1):
            insert_action(
                connection,
                step_id=step_id,
                action_index=index,
                normalized_parameters=None,
                latency_seconds=None,
                **row,
            )
            insert_shield_violation(
                connection,
                step_id=step_id,
                violation_index=index,
                app=row["app"],
                api=row["api"],
                http_method=row["http_method"],
                raw_parameters=row["raw_parameters"],
                predicate="p",
                mode="shadow",
                reason="r",
            )
    return connection, step_progress_identities(step)


def test_the_action_row_the_shield_row_and_the_live_identity_carry_one_text(tmp_path):
    connection, live = _recorded(tmp_path)
    (stored,) = connection.execute("SELECT raw_parameters FROM actions").fetchone()
    (shielded,) = connection.execute("SELECT raw_parameters FROM shield_violations").fetchone()
    (identity,) = live
    assert BYTES_MARKER in stored
    assert stored == shielded
    assert identity.split("|", 1)[1] == stored


def test_the_identity_the_calibration_tool_rebuilds_is_the_live_one(tmp_path):
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "calibrate_stopping_rule", REPOSITORY / "scripts/setup/calibrate_stopping_rule.py"
    )
    calibration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(calibration)
    connection, live = _recorded(tmp_path)
    (episode,) = calibration.episodes_with_steps(connection, "kal")
    assert episode["steps"][0]["progress_identities"] == live


def _calls_json_dumps_on(function: ast.FunctionDef) -> bool:
    return any(
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "dumps"
        for node in ast.walk(function)
    )


def test_no_writer_serialises_the_parameters_itself():
    for relative, names in (
        ("src/zihin/records.py", ("insert_action", "insert_shield_violation")),
        ("src/zihin/recording_agent.py", ("step_progress_identities",)),
    ):
        tree = ast.parse((REPOSITORY / relative).read_text(encoding="utf-8"))
        functions = {
            node.name: node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)
        }
        for name in names:
            assert not _calls_json_dumps_on(functions[name]), f"{relative}:{name}"
            assert "parameter_text" in ast.unparse(functions[name]), f"{relative}:{name}"


def test_the_text_is_measurement_defining():
    assert "src/zihin/parameter_text.py" in MEASUREMENT_DEFINING_PATHS


def test_the_identity_is_the_call_and_its_text():
    assert progress_identity("spotify", "songs", "{}") == "spotify.songs|{}"


def test_reading_the_record_back_needs_no_new_column():
    """The fix writes text into the column that already holds text: no schema change."""
    schema = (REPOSITORY / "src/zihin/schema.sql").read_text(encoding="utf-8")
    connection = sqlite3.connect(":memory:")
    connection.executescript(schema)
    columns = {row[1]: row[2] for row in connection.execute("PRAGMA table_info(actions)")}
    assert columns["raw_parameters"].upper() == "TEXT"
