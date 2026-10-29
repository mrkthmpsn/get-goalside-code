"""Every registered schema version against the committed snapshot of it, failing when a released version changes."""

import json

import pyarrow as pa
import pytest

from goalside.schemas import REGISTRY, SchemaRegistry
from write_schema_snapshot import SNAPSHOT_PATH, add_missing, registered_entries

ADD_COMMAND = "uv run python tests/write_schema_snapshot.py"


def changed_versions(snapshot, registry):
    """Keys of the snapshot entries that differ from the registered version, or are no longer registered."""
    registered = registered_entries(registry)
    return sorted(key for key, entry in snapshot.items() if registered.get(key) != entry)


def missing_versions(snapshot, registry):
    """Keys of the registered versions the snapshot lacks."""
    registered = registered_entries(registry)
    return sorted(key for key in registered if key not in snapshot)


@pytest.fixture(scope="module")
def snapshot():
    return json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))


def test_no_snapshotted_version_has_changed(snapshot):
    changed = changed_versions(snapshot, REGISTRY)
    assert changed == [], (
        f"{changed} differ from tests/schema_snapshot.json. A released schema version is never "
        "edited; register the change as a new version instead."
    )


def test_every_registered_version_is_snapshotted(snapshot):
    missing = missing_versions(snapshot, REGISTRY)
    assert missing == [], f"{missing} are not in tests/schema_snapshot.json; add them with {ADD_COMMAND}"


def test_an_edited_type_and_a_dropped_column_are_caught(make_schema, tmp_path):
    registry = SchemaRegistry()
    registry.register(make_schema())
    path = tmp_path / "snapshot.json"
    assert add_missing(path, registry) == ["test.joints v1"]
    snapshot = json.loads(path.read_text(encoding="utf-8"))

    retyped = SchemaRegistry()
    retyped_columns = pa.schema([("frame", pa.int64()), ("joint", pa.string()), ("x", pa.float32())])
    retyped.register(make_schema(columns=retyped_columns))
    assert changed_versions(snapshot, retyped) == ["test.joints v1"]

    dropped = SchemaRegistry()
    dropped_columns = pa.schema([("frame", pa.int32()), ("x", pa.float32())])
    descriptions = {"frame": "Frame.", "x": "x.", "match_id": "Match.", "period": "Period."}
    dropped.register(make_schema(columns=dropped_columns, column_descriptions=descriptions))
    assert changed_versions(snapshot, dropped) == ["test.joints v1"]


def test_adding_a_version_leaves_existing_entries_alone(make_schema, tmp_path):
    path = tmp_path / "snapshot.json"
    released = json.dumps({"test.joints v1": {"columns": "as released", "partitions": []}})
    path.write_text(released, encoding="utf-8")
    registry = SchemaRegistry()
    registry.register(make_schema())
    registry.register(make_schema(version=2))
    assert add_missing(path, registry) == ["test.joints v2"]
    snapshot = json.loads(path.read_text(encoding="utf-8"))
    assert snapshot["test.joints v1"]["columns"] == "as released"
