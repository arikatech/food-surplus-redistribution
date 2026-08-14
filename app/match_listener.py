"""Wait for and display matching results from MQTT."""

from __future__ import annotations

import json
from typing import Any


def display_match_result(result: dict[str, Any] | None) -> None:
    """Display a match result returned by the processor."""

    print()
    print("=" * 65)
    print("MATCHING RESULT")
    print("=" * 65)

    if result is None:
        print(
            "No matching response was received before the timeout."
        )
        print(
            "The event may still have been processed. "
            "Check the processor terminal."
        )
        return

    candidates = result.get("candidates", [])

    if not candidates:
        print("No compatible matches were found.")
        return

    print(f"Compatible matches found: {len(candidates)}")

    for index, candidate in enumerate(candidates, start=1):
        print()
        print(f"{index}. Candidate")

        donor_name = candidate.get("donor_name")
        recipient_name = candidate.get("recipient_name")

        if donor_name:
            print(f"   Donor: {donor_name}")

        if recipient_name:
            print(f"   Recipient: {recipient_name}")

        print(
            f"   Listing ID: "
            f"{candidate.get('listing_id', 'Unknown')}"
        )
        print(
            f"   Request ID: "
            f"{candidate.get('request_id', 'Unknown')}"
        )

        listing_quantity = candidate.get(
            "listing_quantity"
        )
        listing_unit = (
            candidate.get("listing_unit")
            or candidate.get("unit")
        )

        required_quantity = candidate.get(
            "required_quantity"
        )
        request_unit = (
            candidate.get("request_unit")
            or candidate.get("unit")
        )

        if listing_quantity is not None:
            print(
                f"   Available: "
                f"{listing_quantity} {listing_unit or ''}"
            )

        if required_quantity is not None:
            print(
                f"   Required: "
                f"{required_quantity} {request_unit or ''}"
            )

        suggested_quantity = candidate.get(
            "suggested_quantity"
        )

        if suggested_quantity is not None:
            print(
                f"   Suggested quantity: "
                f"{suggested_quantity} "
                f"{listing_unit or ''}"
            )

        if candidate.get("unit_match") is False:
            print(
                "   Unit note: Listing and request use "
                "different units."
            )

        district_distance = candidate.get(
            "district_distance"
        )

        if district_distance is not None:
            print(
                f"   District distance: "
                f"{district_distance}"
            )

        priority = candidate.get("priority")

        if priority is not None:
            print(f"   Request priority: {priority}")

        score = candidate.get("score")

        if score is not None:
            print(f"   Match score: {score}")

        graph_available = candidate.get(
            "graph_data_available"
        )

        if graph_available is False:
            print(
                "   Graph information: "
                "Not available for this candidate"
            )


def display_raw_match_result(
    result: dict[str, Any],
) -> None:
    """Useful temporarily when checking the result structure."""

    print()
    print("Raw matching response:")
    print(
        json.dumps(
            result,
            indent=2,
            default=str,
        )
    )