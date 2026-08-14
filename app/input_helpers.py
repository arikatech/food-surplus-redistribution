"""Reusable input-validation helpers for the CLI."""

from __future__ import annotations

from enum import Enum
from typing import TypeVar


EnumType = TypeVar("EnumType", bound=Enum)


def read_non_empty(prompt: str) -> str:
    """Read a required string."""

    while True:
        value = input(prompt).strip()

        if value:
            return value

        print("[ERROR] This value cannot be empty.")


def read_optional_text(prompt: str) -> str | None:
    """Read optional text."""

    value = input(prompt).strip()
    return value or None


def read_positive_float(prompt: str) -> float:
    """Read a floating-point number greater than zero."""

    while True:
        raw_value = input(prompt).strip()

        try:
            value = float(raw_value)

            if value > 0:
                return value

        except ValueError:
            pass

        print("[ERROR] Enter a number greater than zero.")


def read_positive_int(prompt: str) -> int:
    """Read an integer greater than zero."""

    while True:
        raw_value = input(prompt).strip()

        try:
            value = int(raw_value)

            if value > 0:
                return value

        except ValueError:
            pass

        print("[ERROR] Enter a whole number greater than zero.")


def read_int_in_range(
    prompt: str,
    minimum: int,
    maximum: int,
) -> int:
    """Read an integer inside an inclusive range."""

    while True:
        raw_value = input(prompt).strip()

        try:
            value = int(raw_value)

            if minimum <= value <= maximum:
                return value

        except ValueError:
            pass

        print(
            f"[ERROR] Enter a number between "
            f"{minimum} and {maximum}."
        )


def select_from_list(
    title: str,
    options: list[str],
) -> int:
    """
    Display numbered options.

    Returns the zero-based index selected by the user.
    """

    if not options:
        raise ValueError("No options are available.")

    print()
    print(title)

    for index, option in enumerate(options, start=1):
        print(f"{index}. {option}")

    choice = read_int_in_range(
        "Choice: ",
        1,
        len(options),
    )

    return choice - 1


def select_enum(
    title: str,
    enum_class: type[EnumType],
) -> EnumType:
    """Display all values of an Enum and return the selected value."""

    values = list(enum_class)

    selected_index = select_from_list(
        title,
        [value.value for value in values],
    )

    return values[selected_index]


def read_comma_separated_list(prompt: str) -> list[str]:
    """Read comma-separated text as a cleaned uppercase list."""

    raw_value = input(prompt).strip()

    if not raw_value:
        return []

    return [
        item.strip().upper()
        for item in raw_value.split(",")
        if item.strip()
    ]


def pause() -> None:
    """Pause until the user presses Enter."""

    input("\nPress Enter to continue...")


def read_non_negative_float(prompt: str) -> float:
    """Read a number greater than or equal to zero."""

    while True:
        raw_value = input(prompt).strip()

        try:
            value = float(raw_value)

            if value >= 0:
                return value

        except ValueError:
            pass

        print("[ERROR] Enter zero or a positive number.")