"""Main command-line menu for SurplusLink."""

from __future__ import annotations

from app.input_helpers import (
    pause,
    read_int_in_range,
)
from app.organisation_actions import (
    register_organisation,
    view_organisations,
)
from app.request_actions import (
    create_recipient_request,
    view_open_requests,
)
from app.surplus_actions import (
    create_surplus_listing,
    view_active_listings,
)


def print_header() -> None:
    print()
    print("=" * 58)
    print("          SURPLUSLINK REDISTRIBUTION SYSTEM")
    print("=" * 58)


def print_menu() -> None:
    print()
    print("1. Register organisation")
    print("2. View organisations")
    print("3. Create surplus listing")
    print("4. Create recipient request")
    print("5. View active listings")
    print("6. View open requests")
    print("7. Exit")
    print()


def main() -> None:
    """Run the SurplusLink command-line application."""

    actions = {
        1: register_organisation,
        2: view_organisations,
        3: create_surplus_listing,
        4: create_recipient_request,
        5: view_active_listings,
        6: view_open_requests,
    }

    while True:
        print_header()
        print_menu()

        choice = read_int_in_range(
            "Select an option: ",
            1,
            7,
        )

        if choice == 7:
            print()
            print("Closing SurplusLink.")
            break

        try:
            actions[choice]()

        except KeyboardInterrupt:
            print()
            print("[CANCELLED] Operation cancelled.")

        except Exception as error:
            print()
            print(f"[ERROR] {error}")

        pause()


if __name__ == "__main__":
    main()