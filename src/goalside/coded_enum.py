"""``CodedEnum``, the base of the enums for providers' categorical values."""

from enum import Enum
from typing import Self


class CodedEnum(Enum):
    """An enum whose members are declared as ``NAME = id, "label"``.

    The value is the ID, so calling the enum with an ID, such as ``EndType(2)``,
    gives the member, and each member also has ``.id`` and ``.label``. The
    value is set in ``__new__``, because a value set in ``__init__`` is left
    out of the lookup by value.
    Subclasses are decorated with ``enum.unique``, which raises when two
    members share an ID.
    """

    id: int
    label: str

    def __new__(cls, id_: int, label: str) -> Self:
        member = object.__new__(cls)
        member._value_ = id_
        member.id = id_
        member.label = label
        return member

    @classmethod
    def from_label(cls, label: str) -> Self:
        """Get the member with a given label.

        Args:
            label: The label, as the provider publishes it.

        Returns:
            The member whose ``label`` equals ``label``.

        Raises:
            ValueError: If no member has the label.
        """
        for member in cls:
            if member.label == label:
                return member
        raise ValueError(f"{label!r} is not a valid {cls.__name__} label")

    @classmethod
    def labels(cls) -> list[str]:
        """Get the members' labels.

        Returns:
            List of labels in ID order.
        """
        members_by_id = sorted(cls, key=lambda member: member.id)
        return [member.label for member in members_by_id]
