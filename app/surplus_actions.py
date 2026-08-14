"""Menu actions for donor surplus listings."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.input_helpers import (
    read_comma_separated_list,
    read_optional_text,
    read_positive_float,
    read_non_negative_float,
    select_enum,
    select_from_list,
)
from app.organisation_actions import (
    organisation_uuid,
    select_organisation,
)
from common.mariadb import get_connection
from common.models import StorageType, Unit
from publishers.donor_publisher import (
    create_surplus_event,
    publish_surplus_event,
)
from app.match_listener import (
    display_match_result,
    display_raw_match_result,
)


def get_categories() -> list[dict]:
    """Return food categories from MariaDB."""

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            """
            SELECT
                category_id,
                name,
                storage_type
            FROM food_category
            ORDER BY category_id
            """
        )

        return cursor.fetchall()

    finally:
        cursor.close()
        connection.close()


def create_surplus_listing() -> None:
    """Collect surplus data and publish an MQTT event."""

    print()
    print("=" * 50)
    print("CREATE SURPLUS LISTING")
    print("=" * 50)

    donor = select_organisation(
        allowed_types=("DONOR", "BOTH"),
        title="Select donor organisation",
    )

    if donor is None:
        return

    categories = get_categories()

    if not categories:
        print("[ERROR] No food categories exist.")
        return

    category_index = select_from_list(
        "Select food category",
        [
            (
                f"{category['name']} "
                f"({category['storage_type']})"
            )
            for category in categories
        ],
    )

    category = categories[category_index]

    quantity = read_positive_float("Quantity: ")

    unit = select_enum(
        "Select unit",
        Unit,
    )

    default_storage_type = StorageType(
        category["storage_type"]
    )

    print()
    print(
        f"Category default storage type: "
        f"{default_storage_type.value}"
    )

    storage_choice = input(
        "Use the default storage type? [Y/n]: "
    ).strip().lower()

    if storage_choice in ("", "y", "yes"):
        storage_type = default_storage_type
    else:
        storage_type = select_enum(
            "Select storage type",
            StorageType,
        )

    available_in_hours = read_non_negative_float(
    "Available in how many hours? Enter 0 for now: "
)

    expires_in_hours = read_positive_float(
        "Expires in how many hours? "
    )

    pickup_start_in_hours = read_non_negative_float(
        "Pickup starts in how many hours? "
    )

    pickup_end_in_hours = read_positive_float(
        "Pickup ends in how many hours? "
    )

    now = datetime.now(timezone.utc)

    available_from = now + timedelta(
        hours=available_in_hours
    )
    expires_at = now + timedelta(
        hours=expires_in_hours
    )
    pickup_start = now + timedelta(
        hours=pickup_start_in_hours
    )
    pickup_end = now + timedelta(
        hours=pickup_end_in_hours
    )

    if expires_at <= available_from:
        print(
            "[ERROR] Expiry must be later than availability."
        )
        return

    if pickup_end <= pickup_start:
        print(
            "[ERROR] Pickup end must be later than "
            "pickup start."
        )
        return

    if pickup_end > expires_at:
        print(
            "[ERROR] Pickup must end before the food expires."
        )
        return

    allergens = read_comma_separated_list(
        "Allergens, comma-separated or blank: "
    )

    notes = read_optional_text(
        "Notes, or leave blank: "
    )

    event = create_surplus_event(
        donor_id=organisation_uuid(donor),
        category_id=category["category_id"],
        quantity=quantity,
        unit=unit,
        storage_type=storage_type,
        available_from=available_from,
        expires_at=expires_at,
        pickup_start=pickup_start,
        pickup_end=pickup_end,
        allergens=allergens,
        notes=notes,
    )

    print()
    print("Surplus event summary")
    print("-" * 50)
    print(f"Donor: {donor['name']}")
    print(f"Category: {category['name']}")
    print(f"Quantity: {quantity} {unit.value}")
    print(f"Storage: {storage_type.value}")
    print(f"Available from: {available_from}")
    print(f"Expires at: {expires_at}")

    confirmation = input(
        "\nPublish this listing? [Y/n]: "
    ).strip().lower()

    if confirmation not in ("", "y", "yes"):
        print("[CANCELLED] Listing was not published.")
        return

    match_result = publish_surplus_event(event)

    print()
    print("[SUCCESS] Surplus listing published.")
    print(f"Event ID: {event.event_id}")
    print(f"Listing ID: {event.listing_id}")

    display_match_result(match_result)

    if match_result is not None:
        display_raw_match_result(match_result)
    print(f"Event ID: {event.event_id}")
    print(f"Listing ID: {event.listing_id}")


def view_active_listings() -> None:
    """Display available surplus listings."""

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            """
            SELECT
                fl.listing_id,
                o.name AS donor_name,
                fc.name AS category_name,
                fl.quantity,
                fl.unit,
                fc.storage_type AS storage_type,
                fl.expires_at,
                fl.status
            FROM food_listing AS fl
            JOIN organisation AS o
                ON o.organisation_id = fl.donor_id
            JOIN food_category AS fc
                ON fc.category_id = fl.category_id
            WHERE fl.status = 'AVAILABLE'
            ORDER BY fl.expires_at
            """
        )

        listings = cursor.fetchall()

    finally:
        cursor.close()
        connection.close()

    print()
    print("=" * 90)
    print("ACTIVE SURPLUS LISTINGS")
    print("=" * 90)

    if not listings:
        print("No active listings were found.")
        return

    for index, listing in enumerate(listings, start=1):
        print()
        print(
            f"{index}. {listing['category_name']} "
            f"from {listing['donor_name']}"
        )
        print(
            f"   Quantity: {listing['quantity']} "
            f"{listing['unit']}"
        )
        print(f"   Storage: {listing['storage_type']}")
        print(f"   Expires: {listing['expires_at']}")
        print(f"   Status: {listing['status']}")