"""TableSchema's checks and rendering, and the schema registry."""

import sys

import pyarrow as pa
import pytest

import goalside.schemas
from goalside.schemas import SchemaRegistry


@pytest.mark.parametrize(
    "overrides, message",
    [
        ({"name": "joints"}, "is not '<provider>.<table>'"),
        ({"name": "Test.Joints"}, "is not '<provider>.<table>'"),
        ({"version": 0}, "version must be"),
        ({"version": True}, "version must be"),
        ({"version": "1"}, "version must be"),
        (
            {"columns": pa.schema([("frame", pa.int32()), ("frame", pa.int64())])},
            "repeat: ['frame']",
        ),
        ({"partitions": (pa.field("frame", pa.int32()),)}, "repeat: ['frame']"),
        ({"partitions": (pa.field("day", pa.date32()),)}, "partitions are integer or string"),
    ],
)
def test_construction_errors(make_schema, overrides, message):
    with pytest.raises(ValueError) as error:
        make_schema(**overrides)
    assert message in str(error.value)


def test_every_column_and_partition_needs_a_description(make_schema):
    descriptions = make_schema().column_descriptions
    without_period = {name: text for name, text in descriptions.items() if name != "period"}
    with pytest.raises(ValueError, match=r"without a description \['period'\]"):
        make_schema(column_descriptions=without_period)
    with pytest.raises(ValueError, match=r"of no column \['y'\]"):
        make_schema(column_descriptions={**descriptions, "y": "Not a column."})


def test_name_parts_and_reader_schema(make_schema):
    schema = make_schema()
    assert (schema.provider, schema.table) == ("test", "joints")
    assert schema.reader_schema.names == ["frame", "joint", "x", "match_id", "period"]
    assert schema.reader_schema.field("match_id").type == pa.int32()


def test_partitions_stored_as_tuple(make_schema):
    partitions = [pa.field("match_id", pa.int32()), pa.field("period", pa.int32())]
    assert make_schema(partitions=partitions).partitions == tuple(partitions)


def test_to_markdown_lists_every_column(make_schema):
    columns = pa.schema(
        [
            pa.field("frame", pa.int32(), nullable=False),
            ("joint", pa.dictionary(pa.int32(), pa.string())),
            ("x", pa.float32()),
        ]
    )
    markdown = make_schema(columns=columns).to_markdown()
    assert markdown.startswith("## test.joints v1\n\nOne row per joint per frame.\n")
    assert "| `frame` | `int32, not null` | Frame number. |" in markdown
    assert "| `joint` | `dictionary<values=string, indices=int32, ordered=0>` |" in markdown
    assert "| `match_id` (partition) | `int32` | Match ID. |" in markdown
    assert markdown.count("\n| `") == 5


def test_duplicate_registration_raises(make_schema):
    registry = SchemaRegistry()
    registry.register(make_schema())
    with pytest.raises(ValueError, match="test.joints v1 is already registered"):
        registry.register(make_schema())


def test_get_returns_given_or_newest_version(make_schema):
    registry = SchemaRegistry()
    v1, v3, v2 = (registry.register(make_schema(version=version)) for version in (1, 3, 2))
    assert registry.get("test.joints", 1) is v1
    assert registry.get("test.joints", 2) is v2
    assert registry.get("test.joints") is v3
    assert registry.versions("test.joints") == [1, 2, 3]
    assert registry.names() == ["test.joints"]


def test_unknown_name_or_version_raises(make_schema):
    registry = SchemaRegistry()
    registry.register(make_schema(version=1))
    registry.register(make_schema(version=2))
    with pytest.raises(KeyError, match=r"registered versions: \[1, 2\]"):
        registry.get("test.joints", 5)
    with pytest.raises(KeyError, match=r"No schema named 'test.other'"):
        registry.get("test.other")


def test_registry_imports_provider_modules_on_first_lookup(tmp_path, monkeypatch):
    (tmp_path / "fake_provider_schemas.py").write_text(
        "import pyarrow as pa\n"
        "from goalside.schemas import TableSchema, register\n"
        "register(TableSchema(\n"
        "    name='fake.events', version=1, columns=pa.schema([('frame', pa.int32())]),\n"
        "    description='One row per event.', column_descriptions={'frame': 'Frame.'},\n"
        "))\n"
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    monkeypatch.setattr(goalside.schemas, "PROVIDER_SCHEMA_MODULES", ["fake_provider_schemas"])
    monkeypatch.setattr(goalside.schemas, "REGISTRY", SchemaRegistry(load_providers=True))
    monkeypatch.delitem(sys.modules, "fake_provider_schemas", raising=False)

    assert goalside.schemas.newest("fake.events").version == 1
    assert goalside.schemas.get_schema("fake.events", 1).table == "events"


def test_registry_without_provider_loading_imports_nothing(monkeypatch):
    monkeypatch.setattr(goalside.schemas, "PROVIDER_SCHEMA_MODULES", ["no_such_module_anywhere"])
    assert SchemaRegistry().names() == []
