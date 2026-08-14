from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


def statements(path: Path) -> list[str]:
    return [part.strip() for part in path.read_text(encoding="utf-8").split(";") if part.strip()]


def main() -> None:
    username = os.getenv("NEO4J_USERNAME", "neo4j")
    password = os.environ["NEO4J_PASSWORD"]
    port = os.getenv("NEO4J_BOLT_PORT", "7687")
    driver = GraphDatabase.driver(f"bolt://localhost:{port}", auth=(username, password))

    try:
        driver.verify_connectivity()
        with driver.session() as session:
            for filename in ("001_constraints.cypher", "002_seed.cypher"):
                for query in statements(ROOT / "database" / "neo4j" / filename):
                    session.run(query).consume()
        print("Neo4j constraints and seed graph loaded.")
    finally:
        driver.close()


if __name__ == "__main__":
    main()
