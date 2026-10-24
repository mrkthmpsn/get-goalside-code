"""The committed schema pages in docs/schemas/ and write_markdown."""

from pathlib import Path

from goalside.schemas import REGISTRY, SchemaRegistry, write_markdown

DOCS = Path(__file__).parents[1] / "docs" / "schemas"

REGENERATE = (
    'uv run python -c "from goalside.schemas import write_markdown; '
    "write_markdown('docs/schemas')\""
)


def test_committed_pages_match_the_registry():
    expected = {
        f"{name}.v{version}.md": REGISTRY.get(name, version).to_markdown()
        for name in REGISTRY.names()
        for version in REGISTRY.versions(name)
    }
    committed = {page.name: page.read_text(encoding="utf-8") for page in DOCS.glob("*.md")}
    assert committed == expected, f"docs/schemas/ is out of date; regenerate it with {REGENERATE}"


def test_write_markdown_writes_one_page_per_version(make_schema, tmp_path):
    registry = SchemaRegistry()
    registry.register(make_schema(version=1))
    registry.register(make_schema(version=2))
    pages = write_markdown(tmp_path / "pages", registry)
    assert [page.name for page in pages] == ["test.joints.v1.md", "test.joints.v2.md"]
    assert pages[1].read_text(encoding="utf-8").startswith("## test.joints v2\n")
