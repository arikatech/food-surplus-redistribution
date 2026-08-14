"""Organisation registration and display actions."""

from __future__ import annotations

from uuid import UUID, uuid4

from common.mariadb import get_connection
from processor.neo4j_service import (
    upsert_organisation_graph,
)
from app.input_helpers import (
    read_non_empty,
    select_from_list,
)


ORGANISATION_TYPES = [
    "DONOR",
    "RECIPIENT",
    "BOTH",
]


def get_districts() -> list[dict]:
    """Return all districts from MariaDB."""

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            """
            SELECT district_id, name
            FROM district
            ORDER BY district_id
            """
        )

        return cursor.fetchall()

    finally:
        cursor.close()
        connection.close()


def get_organisations(
    allowed_types: tuple[str, ...] | None = None,
) -> list[dict]:
    """Return organisations, optionally filtered by type."""

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        if allowed_types:
            placeholders = ", ".join(
                ["%s"] * len(allowed_types)
            )

            query = f"""
                SELECT
                    o.organisation_id,
                    o.name,
                    o.organisation_type,
                    o.contact_email,
                    o.district_id,
                    d.name AS district_name
                FROM organisation AS o
                JOIN district AS d
                    ON d.district_id = o.district_id
                WHERE o.organisation_type IN ({placeholders})
                ORDER BY o.name
            """

            cursor.execute(query, allowed_types)

        else:
            cursor.execute(
                """
                SELECT
                    o.organisation_id,
                    o.name,
                    o.organisation_type,
                    o.contact_email,
                    o.district_id,
                    d.name AS district_name
                FROM organisation AS o
                JOIN district AS d
                    ON d.district_id = o.district_id
                ORDER BY o.name
                """
            )

        return cursor.fetchall()

    finally:
        cursor.close()
        connection.close()


def register_organisation() -> None:
    """Ask for organisation information and save it."""

    print()
    print("=" * 50)
    print("REGISTER ORGANISATION")
    print("=" * 50)

    name = read_non_empty("Organisation name: ")

    type_index = select_from_list(
        "Organisation type",
        ORGANISATION_TYPES,
    )
    organisation_type = ORGANISATION_TYPES[type_index]

    districts = get_districts()

    if not districts:
        print("[ERROR] No districts exist in MariaDB.")
        return

    district_index = select_from_list(
        "Select district",
        [
            f"{district['name']}"
            for district in districts
        ],
    )

    selected_district = districts[district_index]

    contact_email = read_non_empty("Contact email: ")

    organisation_id = uuid4()

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            INSERT INTO organisation (
                organisation_id,
                name,
                organisation_type,
                contact_email,
                district_id
            )
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                str(organisation_id),
                name,
                organisation_type,
                contact_email,
                selected_district["district_id"],
            ),
        )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()
    
    graph_synced = False

    try:
        graph_result = upsert_organisation_graph(
            organisation_id=str(organisation_id),
            name=name,
            organisation_type=organisation_type,
            district_id=int(
                selected_district["district_id"]
            ),
        )

        graph_synced = True

    except Exception as error:
        print()
        print(
            "[WARNING] Organisation was saved in MariaDB, "
            "but Neo4j synchronisation failed."
        )
        print(f"Reason: {error}")

    print()
    print("[SUCCESS] Organisation registered.")
    print(f"ID: {organisation_id}")
    print(f"Name: {name}")
    print(f"Type: {organisation_type}")
    print(f"District: {selected_district['name']}")
    if graph_synced:
        print("[NEO4J] Organisation graph created.")
        print(
            "[NEO4J] Relationship: "
            f"{graph_result['organisation_name']} "
            f"-[:LOCATED_IN]-> "
            f"{graph_result['district_name']}"
        )


def view_organisations() -> None:
    """Display all registered organisations."""

    organisations = get_organisations()

    print()
    print("=" * 78)
    print("REGISTERED ORGANISATIONS")
    print("=" * 78)

    if not organisations:
        print("No organisations are registered.")
        return

    print(
        f"{'No.':<5}"
        f"{'Name':<27}"
        f"{'Type':<13}"
        f"{'District':<15}"
        f"{'Email'}"
    )
    print("-" * 78)

    for index, organisation in enumerate(
        organisations,
        start=1,
    ):
        print(
            f"{index:<5}"
            f"{organisation['name']:<27}"
            f"{organisation['organisation_type']:<13}"
            f"{organisation['district_name']:<15}"
            f"{organisation['contact_email']}"
        )


def select_organisation(
    allowed_types: tuple[str, ...],
    title: str,
) -> dict | None:
    """Allow the user to select an organisation."""

    organisations = get_organisations(allowed_types)

    if not organisations:
        print()
        print(
            "[ERROR] No suitable organisations are registered."
        )
        return None

    selected_index = select_from_list(
        title,
        [
            (
                f"{organisation['name']} — "
                f"{organisation['district_name']} "
                f"({organisation['organisation_type']})"
            )
            for organisation in organisations
        ],
    )

    return organisations[selected_index]


def organisation_uuid(organisation: dict) -> UUID:
    """Convert a database organisation ID into UUID."""

    return UUID(str(organisation["organisation_id"]))