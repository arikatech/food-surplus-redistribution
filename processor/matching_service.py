"""Find compatible food listings and recipient requests."""

from __future__ import annotations

from typing import Any

from common.mariadb import get_connection
from processor.neo4j_service import get_match_graph_details


def find_matches_for_listing(
    listing_id: str,
) -> list[dict[str, Any]]:
    """
    Find active recipient requests for one listing.

    Hard compatibility rules:
    - same food category;
    - active listing and request;
    - listing is available now;
    - listing has not expired;
    - request is still valid.

    Unit, quantity and district differences do not reject candidates.
    """

    query = """
        SELECT
            l.listing_id,
            l.donor_id,
            l.category_id,
            l.quantity AS listing_quantity,
            l.unit AS unit,
            l.unit AS listing_unit,
            l.available_from,
            l.expires_at,

            r.request_id,
            r.recipient_id,
            r.required_quantity,
            r.unit AS request_unit,
            r.priority,
            r.valid_until,

            donor.district_id AS donor_district_id,
            recipient.district_id AS recipient_district_id,

            CASE
                WHEN l.unit = r.unit
                THEN LEAST(
                    l.quantity,
                    r.required_quantity
                )
                ELSE NULL
            END AS suggested_quantity,

            CASE
                WHEN l.unit = r.unit THEN TRUE
                ELSE FALSE
            END AS unit_match

        FROM food_listing AS l

        JOIN recipient_request AS r
            ON r.category_id = l.category_id

        JOIN organisation AS donor
            ON donor.organisation_id = l.donor_id

        JOIN organisation AS recipient
            ON recipient.organisation_id = r.recipient_id

        WHERE l.listing_id = %s

          AND l.status IN (
              'AVAILABLE',
              'PARTIALLY_RESERVED'
          )

          AND r.status IN (
              'OPEN',
              'PARTIALLY_MATCHED'
          )

          AND l.available_from <= UTC_TIMESTAMP()
          AND l.expires_at > UTC_TIMESTAMP()
          AND r.valid_until > UTC_TIMESTAMP()

        ORDER BY
            r.priority DESC,
            l.expires_at ASC
    """

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(query, (listing_id,))
        matches = cursor.fetchall()

        return enrich_matches_with_graph(matches)

    finally:
        cursor.close()
        connection.close()


def find_matches_for_request(
    request_id: str,
) -> list[dict[str, Any]]:
    """
    Find active food listings for one recipient request.

    Unit mismatch and partial quantity do not reject candidates.
    """

    query = """
        SELECT
            l.listing_id,
            l.donor_id,
            l.category_id,
            l.quantity AS listing_quantity,
            l.unit AS unit,
            l.unit AS listing_unit,
            l.available_from,
            l.expires_at,

            r.request_id,
            r.recipient_id,
            r.required_quantity,
            r.unit AS request_unit,
            r.priority,
            r.valid_until,

            donor.district_id AS donor_district_id,
            recipient.district_id AS recipient_district_id,

            CASE
                WHEN l.unit = r.unit
                THEN LEAST(
                    l.quantity,
                    r.required_quantity
                )
                ELSE NULL
            END AS suggested_quantity,

            CASE
                WHEN l.unit = r.unit THEN TRUE
                ELSE FALSE
            END AS unit_match

        FROM recipient_request AS r

        JOIN food_listing AS l
            ON l.category_id = r.category_id

        JOIN organisation AS donor
            ON donor.organisation_id = l.donor_id

        JOIN organisation AS recipient
            ON recipient.organisation_id = r.recipient_id

        WHERE r.request_id = %s

          AND l.status IN (
              'AVAILABLE',
              'PARTIALLY_RESERVED'
          )

          AND r.status IN (
              'OPEN',
              'PARTIALLY_MATCHED'
          )

          AND l.available_from <= UTC_TIMESTAMP()
          AND l.expires_at > UTC_TIMESTAMP()
          AND r.valid_until > UTC_TIMESTAMP()

        ORDER BY
            r.priority DESC,
            l.expires_at ASC
    """

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(query, (request_id,))
        matches = cursor.fetchall()

        return enrich_matches_with_graph(matches)

    finally:
        cursor.close()
        connection.close()


def enrich_matches_with_graph(
    matches: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Add Neo4j information when available.

    Missing Neo4j data must not remove an otherwise valid
    MariaDB candidate.
    """

    enriched_matches: list[dict[str, Any]] = []

    for match in matches:
        graph_details = get_match_graph_details(
            donor_id=str(match["donor_id"]),
            recipient_id=str(match["recipient_id"]),
            category_id=int(match["category_id"]),
        )

        if graph_details is not None:
            match.update(graph_details)
            match["graph_data_available"] = True

        else:
            match["graph_data_available"] = False

            donor_district_id = match["donor_district_id"]
            recipient_district_id = match[
                "recipient_district_id"
            ]

            # We can safely know only whether they are in
            # the same district without Neo4j.
            if donor_district_id == recipient_district_id:
                match["district_distance"] = 0
            else:
                match["district_distance"] = None

        enriched_matches.append(match)

    enriched_matches.sort(
        key=match_sort_key
    )

    return enriched_matches


def match_sort_key(
    match: dict[str, Any],
) -> tuple[int, int, int]:
    """Create a temporary ranking before scoring is added."""

    district_distance = match.get("district_distance")

    if district_distance is None:
        distance_sort_value = 999
    else:
        distance_sort_value = int(district_distance)

    unit_sort_value = (
        0
        if bool(match.get("unit_match"))
        else 1
    )

    priority_sort_value = -int(match["priority"])

    return (
        unit_sort_value,
        distance_sort_value,
        priority_sort_value,
    )