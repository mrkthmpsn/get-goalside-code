"""CodedEnum lookups, and the SkillCorner event type columns against their schemas."""

from enum import unique

import pytest

from goalside.skillcorner.schemas import DYNAMIC_EVENTS, PHASES_OF_PLAY
from goalside.skillcorner.event_types import CodedEnum
from goalside.skillcorner.event_types import (
    DYNAMIC_EVENTS_TYPE_COLUMNS,
    PHASES_OF_PLAY_TYPE_COLUMNS,
    EndType,
)


@unique
class Colour(CodedEnum):
    BLUE = 7, "blue"
    RED = 2, "red"


def test_lookup_by_id_and_by_label():
    assert Colour(7) is Colour.BLUE
    assert Colour.from_label("red") is Colour.RED
    assert (Colour.RED.id, Colour.RED.label, Colour.RED.value) == (2, "red", 2)
    assert EndType(2) is EndType.SHOT


def test_unknown_id_or_label_raises():
    with pytest.raises(ValueError):
        Colour(3)
    with pytest.raises(ValueError, match="green"):
        Colour.from_label("green")


def test_labels_in_id_order():
    assert Colour.labels() == ["red", "blue"]


def test_duplicate_id_is_rejected():
    with pytest.raises(ValueError, match="duplicate"):

        @unique
        class Twice(CodedEnum):
            ONE = 1, "one"
            ALSO_ONE = 1, "also_one"


ALL_TYPE_COLUMNS = {**DYNAMIC_EVENTS_TYPE_COLUMNS, **PHASES_OF_PLAY_TYPE_COLUMNS}.values()


@pytest.mark.parametrize("enum", sorted(set(ALL_TYPE_COLUMNS), key=str))
def test_labels_are_unique_within_each_enum(enum):
    labels = [member.label for member in enum]
    assert len(labels) == len(set(labels))


@pytest.mark.parametrize(
    "schema, type_columns",
    [(DYNAMIC_EVENTS, DYNAMIC_EVENTS_TYPE_COLUMNS), (PHASES_OF_PLAY, PHASES_OF_PLAY_TYPE_COLUMNS)],
)
def test_type_columns_and_their_ids_are_in_the_schema(schema, type_columns):
    names = set(schema.columns.names)
    for column in type_columns:
        assert {column, f"{column}_id"} <= names
