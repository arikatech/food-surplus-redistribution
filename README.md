# Food-Surplus Redistribution Network

An event-driven, multi-model database project using MQTT, MariaDB, MongoDB and Neo4j.

## Phase 1 goal

Start the local infrastructure, create the initial schemas and freeze the version 1.0 event contracts.

## Prerequisites

- Docker Desktop with Docker Compose
- Python 3.11 or newer
- Git

## Start on Windows PowerShell

```powershell
Copy-Item .env.example .env

docker compose up -d

docker compose ps

py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt

python scripts/bootstrap_neo4j.py
python scripts/check_stack.py
```

## Useful interfaces

- Neo4j Browser: http://localhost:7474
- MQTT: localhost:1883
- MariaDB: localhost:3306
- MongoDB: localhost:27017

Credentials are in your local `.env`. Do not commit `.env`.

## Reset all database data

```powershell
docker compose down -v

docker compose up -d
python scripts/bootstrap_neo4j.py
```

## Current repository structure

```text
common/                 Shared Pydantic event contracts
publishers/             Phase 2 event simulators
processor/              Phase 2 MQTT processing service
database/mariadb/       Relational DDL and seed data
database/mongodb/       Collections and indexes
database/neo4j/         Constraints and seed graph
mosquitto/              MQTT broker configuration
scripts/                Setup and health-check utilities
docs/                   Event contracts, data model and checklists
tests/                  Automated tests added throughout the project
```

## Next phase

Phase 2 implements one donor publisher, one recipient publisher and an MQTT subscriber that validates messages and writes raw events to MongoDB.
