"""A team's defensive block at one moment, and a point's place relative to it.

Positions are an array of shape ``(n, 2)``, one row per player: x along the
pitch and y across it, in metres from the centre spot, with the team's own goal
at negative x, so a smaller x is deeper. A provider's coordinates are turned
into that frame first. SkillCorner's tracking positions are turned by negating
both x and y in the periods in which the team attacks right to left, which
keeps the team's left at positive y; event positions are put in tracking's
frame with ``goalside.skillcorner.frames.to_pitch_frame`` and then turned the
same way.

``team_block`` draws three lines along the pitch and two sides across it, by
one of two definitions:

- ``"simple"``, the default: the defensive line halfway between the deepest
  and second-deepest players, the front line halfway between the two players
  furthest forward, the midpoint halfway between those two lines, and each side
  halfway between the widest and second-widest players on that side.
- ``"outermost"``: the defensive and front lines at the deepest and furthest
  forward players, the midpoint halfway between them, and each side at the
  widest player on that side.

The midpoint splits the block into a back half and a front half. The right
side is the one at smaller y, which is the team's right as it faces the
opponent's goal at positive x.

``zone`` places a point along the pitch and across it, ``distance_outside``
gives its distance outside the convex hull of the positions, and ``scaled``
moves it onto a reference block, such as the median lines and sides over many
moments, so that points from different moments can be drawn on one pitch.
"""

from dataclasses import dataclass
from typing import Literal, NamedTuple

import numpy as np
from numpy.typing import ArrayLike
from scipy.spatial import ConvexHull

Definition = Literal["simple", "outermost"]
DEFINITIONS: tuple[Definition, ...] = ("simple", "outermost")
# The fewest players each definition can draw a block from.
MINIMUM_PLAYERS = {"simple": 2, "outermost": 1}

PITCH_HALF_LENGTH = 52.5
PITCH_HALF_WIDTH = 34.0

ALONG_ZONES = ("behind the defensive line", "back half", "front half", "in front of the front line")
ACROSS_ZONES = ("right of the block", "between the sides", "left of the block")

# Metres outside a hull edge's line within which a point counts as on the hull, which
# absorbs the rounding error of a point on an edge.
HULL_TOLERANCE = 1e-9


@dataclass(frozen=True)
class Block:
    """A team's block: three lines along the pitch and two sides across it, in metres.

    A reference block for ``scaled`` can be built from summary values, such as
    ``Block(*medians)``.

    Attributes:
        defensive_line: x of the line at the back of the block.
        midpoint: x of the line halfway between the defensive and front lines.
        front_line: x of the line at the front of the block.
        right_side: y of the side at smaller y, the team's right.
        left_side: y of the side at larger y, the team's left.
    """

    defensive_line: float
    midpoint: float
    front_line: float
    right_side: float
    left_side: float

    @property
    def lines(self) -> tuple[float, float, float]:
        """The defensive line, midpoint and front line, deepest first."""
        return (self.defensive_line, self.midpoint, self.front_line)

    @property
    def sides(self) -> tuple[float, float]:
        """The right side and the left side, smaller y first."""
        return (self.right_side, self.left_side)


class Zone(NamedTuple):
    """A point's zone relative to a block.

    Attributes:
        along: Index into ``ALONG_ZONES``, the number of the block's three
            lines at or behind the point's x: 0 behind the defensive line, 1 in
            the back half, 2 in the front half, 3 in front of the front line.
        across: Index into ``ACROSS_ZONES``: 0 at a y smaller than the right
            side's, 2 at a y larger than the left side's, and 1 between the
            sides or on either of them.
    """

    along: int
    across: int


def team_block(positions: ArrayLike, definition: Definition = "simple") -> Block:
    """Function to get a team's block from its players' positions at one moment.

    Args:
        positions: Shape ``(n, 2)``, each player's x and y in metres, with the
            team's own goal at negative x.
        definition: ``"simple"``, from the two outermost players at each end
            and side, or ``"outermost"``, from the single outermost player.

    Returns:
        The ``Block``, with its lines in order from deepest.

    Raises:
        ValueError: If ``positions`` is not shaped ``(n, 2)`` or holds a value
            that is not finite, if ``definition`` is neither ``"simple"`` nor
            ``"outermost"``, or if there are fewer than two positions for
            ``"simple"`` or none for ``"outermost"``.
    """
    if definition not in DEFINITIONS:
        raise ValueError(f"definition must be one of {DEFINITIONS}, got {definition!r}")
    positions = _as_positions(positions)
    if len(positions) < MINIMUM_PLAYERS[definition]:
        raise ValueError(
            f"the {definition!r} block needs at least {MINIMUM_PLAYERS[definition]} "
            f"positions, got {len(positions)}"
        )
    x = np.sort(positions[:, 0])
    y = np.sort(positions[:, 1])
    if definition == "simple":
        defensive_line, front_line = x[:2].mean(), x[-2:].mean()
        right_side, left_side = y[:2].mean(), y[-2:].mean()
    else:
        defensive_line, front_line = x[0], x[-1]
        right_side, left_side = y[0], y[-1]
    midpoint = (defensive_line + front_line) / 2
    return Block(
        defensive_line=float(defensive_line),
        midpoint=float(midpoint),
        front_line=float(front_line),
        right_side=float(right_side),
        left_side=float(left_side),
    )


def zone(x: float, y: float, block: Block) -> Zone:
    """Function to get the zone of the point (``x``, ``y``) relative to a block.

    A point on a line counts as in front of it, and a point on a side as
    between the sides.

    Args:
        x: The point's x in metres, in the block's frame.
        y: The point's y in metres, in the block's frame.
        block: The block to place the point against.

    Returns:
        The point's ``Zone``.
    """
    x, y = float(x), float(y)
    along = int(np.searchsorted(block.lines, x, side="right"))
    if y < block.right_side:
        across = 0
    elif y > block.left_side:
        across = 2
    else:
        across = 1
    return Zone(along=along, across=across)


def distance_outside(x: float, y: float, positions: ArrayLike) -> float:
    """Function to get the distance from the point (``x``, ``y``) to the convex hull of the positions.

    Args:
        x: The point's x in metres.
        y: The point's y in metres.
        positions: Shape ``(n, 2)``, the x and y of three or more players, in
            the point's frame.

    Returns:
        Metres from the point to the nearest point of the hull, 0 for a point
        inside the hull or on its outline.

    Raises:
        ValueError: If ``positions`` is not shaped ``(n, 2)``, holds a value
            that is not finite, or has fewer than three rows.
        scipy.spatial.QhullError: If every position is on one straight line.
    """
    positions = _as_positions(positions)
    if len(positions) < 3:
        raise ValueError(f"a convex hull needs at least 3 positions, got {len(positions)}")
    point = np.array([x, y], dtype=np.float64)
    hull = ConvexHull(positions)
    # Each row of equations is an edge's outward unit normal and offset, so this is the
    # point's distance outside each edge's line, negative on the inner side.
    if (hull.equations[:, :2] @ point + hull.equations[:, 2] <= HULL_TOLERANCE).all():
        return 0.0
    start = positions[hull.vertices]
    step = np.roll(start, -1, axis=0) - start
    share_along_edge = np.clip(((point - start) * step).sum(axis=1) / (step**2).sum(axis=1), 0, 1)
    nearest = start + share_along_edge[:, None] * step
    return float(np.linalg.norm(nearest - point, axis=1).min())


def scaled(
    x: float,
    y: float,
    block: Block,
    reference: Block,
    half_length: float = PITCH_HALF_LENGTH,
    half_width: float = PITCH_HALF_WIDTH,
) -> tuple[float, float]:
    """Function to move the point (``x``, ``y``) from its block onto a reference block.

    Along the pitch the markers are the own goal line (``-half_length``), the
    block's three lines and the far goal line (``half_length``), and the point
    keeps its share of the way between the two markers either side of it.
    Across the pitch, a point between the sides keeps its share of the way from
    the right side to the left, and a point outside them its share of the way
    from the nearer side to that touchline (``-half_width`` or ``half_width``).
    A point beyond a goal line or a touchline keeps the share it has of the
    nearest gap, which is then below 0 or above 1. Where the gap holding the
    point has no width, as between the sides of a block whose sides coincide,
    the point goes to the reference's marker at the start of the gap.

    Args:
        x: The point's x in metres, in the block's frame.
        y: The point's y in metres, in the block's frame.
        block: The point's own block.
        reference: The block to move the point onto.
        half_length: Half the pitch's length in metres.
        half_width: Half the pitch's width in metres.

    Returns:
        The point's x and y on the reference block, in metres.
    """
    x, y = float(x), float(y)
    point_zone = zone(x, y, block)
    markers = (-half_length, *block.lines, half_length)
    reference_markers = (-half_length, *reference.lines, half_length)
    i = point_zone.along
    scaled_x = _carry(x, markers[i], markers[i + 1], reference_markers[i], reference_markers[i + 1])
    if point_zone.across == 0:
        scaled_y = _carry(y, block.right_side, -half_width, reference.right_side, -half_width)
    elif point_zone.across == 1:
        scaled_y = _carry(y, block.right_side, block.left_side, reference.right_side, reference.left_side)
    else:
        scaled_y = _carry(y, block.left_side, half_width, reference.left_side, half_width)
    return scaled_x, scaled_y


def _as_positions(positions: ArrayLike) -> np.ndarray:
    """Positions as a float64 array of shape ``(n, 2)``, checked to be finite."""
    array = np.asarray(positions, dtype=np.float64)
    if array.ndim != 2 or array.shape[1] != 2:
        raise ValueError(f"positions must be shaped (n, 2), got {array.shape}")
    if not np.isfinite(array).all():
        raise ValueError("positions must all be finite")
    return array


def _carry(value: float, low: float, high: float, reference_low: float, reference_high: float) -> float:
    """The value moved from the gap ``low`` to ``high`` onto the gap ``reference_low`` to ``reference_high``, at the same share of the way across."""
    share = 0.0 if high == low else (value - low) / (high - low)
    return reference_low + share * (reference_high - reference_low)
