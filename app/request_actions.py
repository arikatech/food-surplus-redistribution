"""Menu actions for recipient requests."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.input_helpers import (
    read_optional_text,
    read_positive_float,
    read_int_in_range,
    select_enum,
    select_from_list,
)
from app.organisation_actions import (
    organisation_uuid,
    select_organisation,
)
from app.surplus_actions import get_categories
from common.mariadb import get_connection
from common.models import StorageType, Unit
from publishers.recipient_publisher import (
    create_recipient_request_event,
    publish_recipient_request_event,
)
from app.match_listener import (
    display_match_result,
    display_raw_match_result,
)


def select_storage_types() -> list[StorageType]:
    """Allow selection of accepted storage types."""

    print()
    print("Accepted storage types")
    print("1. Use the category default only")
    print("2. Select multiple accepted storage types")

    choice = read_int_in_range(
        "Choice: ",
        1,
        2,
    )

    if choice == 1:
        return []

    accepted_types: list[StorageType] = []

    for storage_type in StorageType:
        answer = input(
            f"Accept {storage_type.value}? [y/N]: "
        ).strip().lower()

        if answer in ("y", "yes"):
            accepted_types.append(storage_type)

    return accepted_types


def create_recipient_request() -> None:
    """Collect request information and publish it."""

    print()
    print("=" * 50)
    print("CREATE RECIPIENT REQUEST")
    print("=" * 50)

    recipient = select_organisation(
        allowed_types=("RECIPIENT", "BOTH"),
        title="Select recipient organisation",
    )

    if recipient is None:
        return

    categories = get_categories()

    if not categories:
        print("[ERROR] No food categories exist.")
        return

    category_index = select_from_list(
        "Select required food category",
        [
            (
                f"{category['name']} "
                f"({category['storage_type']})"
            )
            for category in categories
        ],
    )

    category = categories[category_index]

    required_quantity = read_positive_float(
        "Required quantity: "
    )

    unit = select_enum(
        "Select unit",
        Unit,
    )

    valid_for_hours = read_positive_float(
        "Request remains valid for how many hours? "
    )

    priority = read_int_in_range(
        "Priority from 1 (low) to 5 (urgent): ",
        1,
        5,
    )

    accepted_storage_types = select_storage_types()

    notes = read_optional_text(
        "Notes, or leave blank: "
    )

    valid_until = (
        datetime.now(timezone.utc)
        + timedelta(hours=valid_for_hours)
    )

    event = create_recipient_request_event(
        recipient_id=organisation_uuid(recipient),
        category_id=category["category_id"],
        required_quantity=required_quantity,
        unit=unit,
        valid_until=valid_until,
        priority=priority,
        accepted_storage_types=accepted_storage_types,
        notes=notes,
    )

    print()
    print("Recipient request summary")
    print("-" * 50)
    print(f"Recipient: {recipient['name']}")
    print(f"Category: {category['name']}")
    print(
        f"Quantity: {required_quantity} {unit.value}"
    )
    print(f"Priority: {priority}")
    print(f"Valid until: {valid_until}")

    confirmation = input(
        "\nPublish this request? [Y/n]: "
    ).strip().lower()

    if confirmation not in ("", "y", "yes"):
        print("[CANCELLED] Request was not published.")
        return

    match_result = publish_recipient_request_event(
        event
    )

    print()
    print("[SUCCESS] Recipient request published.")
    print(f"Event ID: {event.event_id}")
    print(f"Request ID: {event.request_id}")

    display_match_result(match_result)

    if match_result is not None:
        display_raw_match_result(match_result)
    print(f"Event ID: {event.event_id}")
    print(f"Request ID: {event.request_id}")


def view_open_requests() -> None:
    """Display open recipient requests."""

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            """
            SELECT
                rr.request_id,
                o.name AS recipient_name,
                fc.name AS category_name,
                rr.required_quantity,
                rr.unit,
                rr.priority,
                rr.valid_until,
                rr.status
            FROM recipient_request AS rr
            JOIN organisation AS o
                ON o.organisation_id = rr.recipient_id
            JOIN food_category AS fc
                ON fc.category_id = rr.category_id
            WHERE rr.status IN (
                'OPEN',
                'PARTIALLY_MATCHED'
            )
            ORDER BY
                rr.priority DESC,
                rr.valid_until
            """
        )

        requests = cursor.fetchall()

    finally:
        cursor.close()
        connection.close()

    print()
    print("=" * 90)
    print("OPEN RECIPIENT REQUESTS")
    print("=" * 90)

    if not requests:
        print("No open recipient requests were found.")
        return

    for index, request in enumerate(requests, start=1):
        print()
        print(
            f"{index}. {request['recipient_name']} needs "
            f"{request['category_name']}"
        )
        print(
            f"   Quantity: "
            f"{request['required_quantity']} "
            f"{request['unit']}"
        )
        print(f"   Priority: {request['priority']}")
        print(f"   Valid until: {request['valid_until']}")
        print(f"   Status: {request['status']}")