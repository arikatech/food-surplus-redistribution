"""Neo4j graph queries used during food matching."""

from __future__ import annotations

import os
from typing import Any

from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv()


NEO4J_URI = os.getenv(
    "NEO4J_URI",
    "bolt://localhost:7687",
)
NEO4J_USER = os.getenv(
    "NEO4J_USER",
    "neo4j",
)
NEO4J_PASSWORD = os.environ["NEO4J_PASSWORD"]


_driver = GraphDatabase.driver(
    NEO4J_URI,
    auth=(
        NEO4J_USER,
        NEO4J_PASSWORD,
    ),
)


def close_neo4j_driver() -> None:
    """Close the shared Neo4j driver."""

    _driver.close()

def upsert_organisation_graph(
    *,
    organisation_id: str,
    name: str,
    organisation_type: str,
    district_id: int,
) -> dict[str, Any]:
    """
    Create or update an organisation in Neo4j.

    The organisation is connected to exactly one district.
    MariaDB remains the source of truth.
    """

    query = """
        MATCH (district:District {
            district_id: $district_id
        })

        MERGE (organisation:Organisation {
            organisation_id: $organisation_id
        })

        SET
            organisation.name = $name,
            organisation.type = $organisation_type

        WITH organisation, district

        OPTIONAL MATCH
            (organisation)-[
                old_location:LOCATED_IN
            ]->(:District)

        DELETE old_location

        MERGE
            (organisation)-[:LOCATED_IN]->(district)

        RETURN
            organisation.organisation_id
                AS organisation_id,
            organisation.name
                AS organisation_name,
            organisation.type
                AS organisation_type,
            district.district_id
                AS district_id,
            district.name
                AS district_name
    """

    with _driver.session() as session:
        result = session.run(
            query,
            organisation_id=organisation_id,
            name=name,
            organisation_type=organisation_type,
            district_id=district_id,
        )

        record = result.single()

        if record is None:
            raise ValueError(
                f"District {district_id} does not exist in Neo4j."
            )

        return record.data()

def upsert_donor_supply_graph(
    *,
    donor_id: str,
    category_id: int,
) -> dict[str, Any]:
    """
    Record that a donor can supply a food category.

    The donor organisation and category must already exist
    in Neo4j.
    """

    query = """
        MATCH (donor:Organisation {
            organisation_id: $donor_id
        })

        MATCH (category:FoodCategory {
            category_id: $category_id
        })

        MERGE
            (donor)-[
                relationship:CAN_SUPPLY
            ]->(category)

        ON CREATE SET
            relationship.first_seen_at = datetime()

        SET
            relationship.last_seen_at = datetime()

        RETURN
            donor.organisation_id AS donor_id,
            donor.name AS donor_name,
            category.category_id AS category_id,
            category.name AS category_name
    """

    with _driver.session() as session:
        result = session.run(
            query,
            donor_id=donor_id,
            category_id=category_id,
        )

        record = result.single()

        if record is None:
            raise ValueError(
                "Cannot create CAN_SUPPLY relationship. "
                f"Donor {donor_id} or category "
                f"{category_id} does not exist in Neo4j."
            )

        return record.data()

def upsert_recipient_need_graph(
    *,
    recipient_id: str,
    category_id: int,
) -> dict[str, Any]:
    """
    Record that a recipient needs a food category.

    The recipient organisation and food category must already
    exist in Neo4j.
    """

    query = """
        MATCH (recipient:Organisation {
            organisation_id: $recipient_id
        })

        MATCH (category:FoodCategory {
            category_id: $category_id
        })

        MERGE
            (recipient)-[
                relationship:NEEDS
            ]->(category)

        ON CREATE SET
            relationship.first_seen_at = datetime()

        SET
            relationship.last_seen_at = datetime()

        RETURN
            recipient.organisation_id AS recipient_id,
            recipient.name AS recipient_name,
            category.category_id AS category_id,
            category.name AS category_name
    """

    with _driver.session() as session:
        result = session.run(
            query,
            recipient_id=recipient_id,
            category_id=category_id,
        )

        record = result.single()

        if record is None:
            raise ValueError(
                "Cannot create NEEDS relationship. "
                f"Recipient {recipient_id} or category "
                f"{category_id} does not exist in Neo4j."
            )

        return record.data()

def get_match_graph_details(
    *,
    donor_id: str,
    recipient_id: str,
    category_id: int,
) -> dict[str, Any] | None:
    """
    Check graph compatibility and return district path details.

    The candidate is graph-compatible when:
    - the donor can supply the category;
    - the recipient needs the category;
    - both organisations are linked to districts;
    - a district path exists.
    """

    query = """
        MATCH
            (donor:Organisation {
                organisation_id: $donor_id
            })
            -[:CAN_SUPPLY]->
            (category:FoodCategory {
                category_id: $category_id
            })

        MATCH
            (recipient:Organisation {
                organisation_id: $recipient_id
            })
            -[:NEEDS]->
            (category)

        MATCH
            (donor)-[:LOCATED_IN]->
            (donor_district:District)

        MATCH
            (recipient)-[:LOCATED_IN]->
            (recipient_district:District)

        OPTIONAL MATCH path = shortestPath(
            (donor_district)
            -[:ADJACENT_TO*0..5]->
            (recipient_district)
        )

        RETURN
            donor_district.district_id
                AS donor_district_id,
            donor_district.name
                AS donor_district_name,

            recipient_district.district_id
                AS recipient_district_id,
            recipient_district.name
                AS recipient_district_name,

            CASE
                WHEN path IS NULL THEN NULL
                ELSE length(path)
            END AS district_distance,

            CASE
                WHEN path IS NULL THEN []
                ELSE [
                    district IN nodes(path)
                    | district.name
                ]
            END AS district_path
    """

    with _driver.session() as session:
        result = session.run(
            query,
            donor_id=donor_id,
            recipient_id=recipient_id,
            category_id=category_id,
        )

        record = result.single()

        if record is None:
            return None

        data = record.data()

        if data["district_distance"] is None:
            return None

        return data