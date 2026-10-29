"""Add every registered schema version that ``schema_snapshot.json`` lacks.

Run with ``uv run python tests/write_schema_snapshot.py`` after registering a
new schema version. Entries already in the snapshot are left as they are, so a
change to a released version shows as an edit to the file.

An entry holds a version's columns in order, as ``[name, Arrow type,
nullable]``, and its partitions the same way. Descriptions are left out, so
their wording can be improved without a new version.
"""

import json
from pathlib import Path

from goalside.schemas import REGISTRY, SchemaRegistry, TableSchema

SNAPSHOT_PATH = Path(__file__).with_name("schema_snapshot.json")


def snapshot_key(schema: TableSchema) -> str:
    """Get a schema version's key in the snapshot, such as ``"skillcorner.tracking v1"``."""
    return f"{schema.name} v{schema.version}"


def snapshot_entry(schema: TableSchema) -> dict[str, list[list]]:
    """Get the snapshot entry of one schema version: its columns and partitions, in order.

    Args:
        schema: The schema version.

    Returns:
        Dict with ``columns`` and ``partitions``, each a list of ``[name, Arrow type, nullable]``.
    """
    columns = [[field.name, str(field.type), field.nullable] for field in schema.columns]
    partitions = [[field.name, str(field.type), field.nullable] for field in schema.partitions]
    return {"columns": columns, "partitions": partitions}


def registered_entries(registry: SchemaRegistry) -> dict[str, dict[str, list[list]]]:
    """Get the snapshot entry of every version in a registry.

    Args:
        registry: The registry to read.

    Returns:
        Dict of ``snapshot_key`` to ``snapshot_entry``, one per registered version.
    """
    entries = {}
    for name in registry.names():
        for version in registry.versions(name):
            schema = registry.get(name, version)
            entries[snapshot_key(schema)] = snapshot_entry(schema)
    return entries


def add_missing(path: Path = SNAPSHOT_PATH, registry: SchemaRegistry = REGISTRY) -> list[str]:
    """Add the registered versions the snapshot file lacks, leaving existing entries as they are.

    Args:
        path: The snapshot file; it is created if missing.
        registry: The registry to take versions from.

    Returns:
        List of the keys added, in key order.
    """
    snapshot = {}
    if path.exists():
        text = path.read_text(encoding="utf-8")
        snapshot = json.loads(text)
    registered = registered_entries(registry)
    added = sorted(key for key in registered if key not in snapshot)
    for key in added:
        snapshot[key] = registered[key]
    formatted = _format_snapshot(snapshot)
    path.write_text(formatted, encoding="utf-8")
    return added


def _format_snapshot(snapshot: dict) -> str:
    """Write the snapshot as JSON with one column per line, so a change shows as one changed line."""
    blocks = []
    for key, entry in sorted(snapshot.items()):
        parts = []
        for part in ("columns", "partitions"):
            rows = entry[part]
            if isinstance(rows, list) and rows:
                lines = ",\n".join("      " + json.dumps(row) for row in rows)
                parts.append(f'    "{part}": [\n{lines}\n    ]')
            else:
                parts.append(f'    "{part}": {json.dumps(rows)}')
        body = ",\n".join(parts)
        blocks.append(f"  {json.dumps(key)}: {{\n{body}\n  }}")
    return "{\n" + ",\n".join(blocks) + "\n}\n"


if __name__ == "__main__":
    added_keys = add_missing()
    print("added: " + (", ".join(added_keys) if added_keys else "nothing"))
