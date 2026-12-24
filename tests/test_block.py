"""A team's block, a point's zone, its distance outside the players' outline, and its scaled position."""

import numpy as np
import pytest
from scipy.spatial import QhullError

from goalside.block import (
    ACROSS_ZONES,
    ALONG_ZONES,
    Block,
    Zone,
    distance_outside,
    scaled,
    team_block,
    zone,
)

# Five players: sorted x is -30, -28, -10, 5, 12 and sorted y is -20, -5, 0, 10, 25.
POSITIONS = np.array([[-30.0, -20.0], [-28.0, 10.0], [-10.0, 0.0], [5.0, -5.0], [12.0, 25.0]])
SIMPLE = Block(defensive_line=-29.0, midpoint=-10.25, front_line=8.5, right_side=-12.5, left_side=17.5)
OUTERMOST = Block(defensive_line=-30.0, midpoint=-9.0, front_line=12.0, right_side=-20.0, left_side=25.0)
REFERENCE = Block(defensive_line=-35.0, midpoint=-15.0, front_line=5.0, right_side=-20.0, left_side=20.0)
SQUARE = np.array([[0.0, 0.0], [10.0, 0.0], [10.0, 10.0], [0.0, 10.0], [5.0, 5.0]])


def random_positions(generator, count):
    """``count`` positions spread over a 105 by 68 m pitch."""
    return generator.uniform((-52.5, -34.0), (52.5, 34.0), size=(count, 2))


@pytest.mark.parametrize(("definition", "expected"), [("simple", SIMPLE), ("outermost", OUTERMOST)])
def test_team_block_draws_each_definition(definition, expected):
    assert team_block(POSITIONS, definition) == expected


def test_team_block_defaults_to_simple():
    assert team_block(POSITIONS) == SIMPLE


def test_team_block_is_the_same_whatever_the_players_order():
    assert team_block(POSITIONS[::-1]) == SIMPLE


def test_simple_block_takes_both_players_level_at_the_back():
    positions = np.array([[-20.0, -10.0], [-20.0, 10.0], [0.0, 0.0], [10.0, 5.0]])
    block = team_block(positions, "simple")
    assert block.defensive_line == -20.0
    assert block.front_line == 5.0
    assert block.midpoint == -7.5


def test_simple_block_of_two_players_has_its_lines_and_sides_together():
    block = team_block([[-10.0, -3.0], [4.0, 7.0]], "simple")
    assert block == Block(-3.0, -3.0, -3.0, 2.0, 2.0)


def test_outermost_block_of_one_player_has_its_lines_and_sides_on_that_player():
    assert team_block([[3.0, -4.0]], "outermost") == Block(3.0, 3.0, 3.0, -4.0, -4.0)


def test_block_lines_and_sides_are_in_order_and_outermost_encloses_simple():
    generator = np.random.default_rng(7)
    for _ in range(500):
        positions = random_positions(generator, generator.integers(2, 11))
        simple = team_block(positions, "simple")
        outermost = team_block(positions, "outermost")
        for block in (simple, outermost):
            assert block.defensive_line <= block.midpoint <= block.front_line
            assert block.right_side <= block.left_side
        assert outermost.defensive_line <= simple.defensive_line
        assert simple.front_line <= outermost.front_line
        assert outermost.right_side <= simple.right_side
        assert simple.left_side <= outermost.left_side


def test_team_block_takes_float32_positions_at_their_float64_values():
    positions = POSITIONS.astype(np.float32) + np.float32(0.01)
    assert team_block(positions) == team_block(positions.astype(np.float64))


def test_block_lines_and_sides_properties():
    assert SIMPLE.lines == (-29.0, -10.25, 8.5)
    assert SIMPLE.sides == (-12.5, 17.5)


@pytest.mark.parametrize(
    ("positions", "definition", "message"),
    [
        (np.zeros(4), "simple", "shaped"),
        (np.zeros((4, 3)), "simple", "shaped"),
        ([[0.0, 0.0], [np.nan, 1.0]], "simple", "finite"),
        ([[0.0, 0.0], [np.inf, 1.0]], "outermost", "finite"),
        ([[0.0, 0.0]], "simple", "at least 2"),
        (np.empty((0, 2)), "outermost", "at least 1"),
        (POSITIONS, "pair", "definition"),
    ],
)
def test_team_block_raises_on_bad_input(positions, definition, message):
    with pytest.raises(ValueError, match=message):
        team_block(positions, definition)


@pytest.mark.parametrize(
    ("x", "along"),
    [(-35.0, 0), (-29.0, 1), (-20.0, 1), (-10.25, 2), (0.0, 2), (8.5, 3), (30.0, 3)],
)
def test_zone_along_counts_the_lines_at_or_behind_the_point(x, along):
    assert zone(x, 0.0, SIMPLE).along == along


@pytest.mark.parametrize(
    ("y", "across"),
    [(-20.0, 0), (-12.5, 1), (0.0, 1), (17.5, 1), (20.0, 2)],
)
def test_zone_across_puts_points_on_a_side_between_the_sides(y, across):
    assert zone(0.0, y, SIMPLE).across == across


def test_zone_labels_cover_every_index():
    assert len(ALONG_ZONES) == 4
    assert len(ACROSS_ZONES) == 3
    assert zone(-40.0, 30.0, SIMPLE) == Zone(along=0, across=2)


def test_zone_of_a_block_with_its_lines_together():
    block = Block(0.0, 0.0, 0.0, -5.0, 5.0)
    assert zone(-0.1, 0.0, block).along == 0
    assert zone(0.0, 0.0, block).along == 3


@pytest.mark.parametrize(("x", "y"), [(5.0, 2.0), (10.0, 5.0), (5.0, 0.0), (0.0, 0.0), (10.0, 10.0)])
def test_distance_outside_is_zero_inside_and_on_the_outline(x, y):
    assert distance_outside(x, y, SQUARE) == 0.0


def test_distance_outside_beside_an_edge_is_the_perpendicular_distance():
    assert distance_outside(13.0, 5.0, SQUARE) == pytest.approx(3.0)
    assert distance_outside(5.0, -2.5, SQUARE) == pytest.approx(2.5)


def test_distance_outside_beyond_a_corner_is_the_distance_to_the_corner():
    assert distance_outside(13.0, 14.0, SQUARE) == pytest.approx(5.0)
    assert distance_outside(-3.0, -4.0, SQUARE) == pytest.approx(5.0)


def test_distance_outside_a_triangle_off_a_slanted_edge():
    triangle = np.array([[0.0, 0.0], [4.0, 0.0], [0.0, 4.0]])
    # The edge from (4, 0) to (0, 4) is x + y = 4, so (3, 3) is 2 / sqrt(2) beyond it.
    assert distance_outside(3.0, 3.0, triangle) == pytest.approx(np.sqrt(2.0))


def test_distance_outside_raises_on_too_few_positions():
    with pytest.raises(ValueError, match="at least 3"):
        distance_outside(0.0, 0.0, SQUARE[:2])


def test_distance_outside_raises_on_positions_in_a_line():
    with pytest.raises(QhullError):
        distance_outside(0.0, 0.0, [[0.0, 0.0], [1.0, 1.0], [2.0, 2.0]])


def test_scaled_onto_its_own_block_leaves_the_point_where_it_is():
    generator = np.random.default_rng(11)
    for x, y in generator.uniform((-70.0, -45.0), (70.0, 45.0), size=(200, 2)):
        assert scaled(x, y, SIMPLE, SIMPLE) == pytest.approx((x, y))


@pytest.mark.parametrize(
    ("x", "expected_x"),
    [
        (-52.5, -52.5),
        (-29.0, -35.0),
        (-10.25, -15.0),
        (8.5, 5.0),
        (52.5, 52.5),
    ],
)
def test_scaled_puts_each_marker_on_the_reference_marker(x, expected_x):
    assert scaled(x, 0.0, SIMPLE, REFERENCE)[0] == pytest.approx(expected_x)


@pytest.mark.parametrize(
    ("x", "expected_x"),
    [
        (-40.75, -43.75),  # halfway from the own goal line to the defensive line
        (-19.625, -25.0),  # halfway through the back half
        (-0.875, -5.0),  # halfway through the front half
        (19.5, 16.875),  # a quarter of the way from the front line to the far goal line
    ],
)
def test_scaled_keeps_the_share_of_the_way_through_each_gap_along(x, expected_x):
    assert scaled(x, 0.0, SIMPLE, REFERENCE)[0] == pytest.approx(expected_x)


def test_scaled_beyond_the_goal_lines_carries_on_from_the_nearest_gap():
    # One gap's length beyond the own goal line, and two beyond the front line.
    assert scaled(-76.0, 0.0, SIMPLE, REFERENCE)[0] == pytest.approx(-70.0)
    assert scaled(96.5, 0.0, SIMPLE, REFERENCE)[0] == pytest.approx(100.0)


@pytest.mark.parametrize(
    ("y", "expected_y"),
    [
        (-12.5, -20.0),  # on the right side
        (2.5, 0.0),  # halfway between the sides
        (17.5, 20.0),  # on the left side
        (25.75, 27.0),  # halfway from the left side to the touchline
        (-23.25, -27.0),  # halfway from the right side to the touchline
        (34.0, 34.0),
        (-34.0, -34.0),
        (50.5, 48.0),  # a gap's width beyond the left touchline
        (-55.5, -48.0),  # a gap's width beyond the right touchline
    ],
)
def test_scaled_across_inside_and_wide_of_the_block(y, expected_y):
    assert scaled(0.0, y, SIMPLE, REFERENCE)[1] == pytest.approx(expected_y)


def test_scaled_from_a_block_with_its_sides_together():
    block = Block(-3.0, -3.0, -3.0, 2.0, 2.0)
    assert scaled(0.0, 2.0, block, REFERENCE)[1] == REFERENCE.right_side
    assert scaled(0.0, 10.0, block, REFERENCE)[1] == pytest.approx(20.0 + 0.25 * 14.0)


def test_scaled_uses_the_pitch_size_given():
    point = scaled(-60.0, 40.0, SIMPLE, REFERENCE, half_length=60.0, half_width=40.0)
    assert point == pytest.approx((-60.0, 40.0))
    # Halfway from the own goal line to the defensive line, on a 120 by 80 m pitch.
    assert scaled(-44.5, 0.0, SIMPLE, REFERENCE, half_length=60.0)[0] == pytest.approx(-47.5)
