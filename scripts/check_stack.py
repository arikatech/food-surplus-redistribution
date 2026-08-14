from __future__ import annotations

import os
import threading
import time
import uuid
from pathlib import Path

import pymysql
import paho.mqtt.client as mqtt
from dotenv import load_dotenv
from neo4j import GraphDatabase
from pymongo import MongoClient

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


def retry(label: str, fn, attempts: int = 20, delay: float = 2.0) -> None:
    last_error: Exception | None = None
    for _ in range(attempts):
        try:
            fn()
            print(f"[OK] {label}")
            return
        except Exception as exc:  # setup utility: show final exception after retries
            last_error = exc
            time.sleep(delay)
    raise RuntimeError(f"{label} failed after {attempts} attempts: {last_error}")


def check_mariadb() -> None:
    connection = pymysql.connect(
        host="127.0.0.1",
        port=int(os.getenv("MARIADB_PORT", "3306")),
        user=os.environ["MARIADB_USER"],
        password=os.environ["MARIADB_PASSWORD"],
        database=os.environ["MARIADB_DATABASE"],
        connect_timeout=5,
    )
    try:
        cursor = connection.cursor()
        cursor.execute("SELECT COUNT(*) FROM food_category")
        count = cursor.fetchone()[0]
        if count < 1:
            raise RuntimeError("MariaDB seed data is missing")
    finally:
        connection.close()


def check_mongodb() -> None:
    username = os.environ["MONGO_ROOT_USERNAME"]
    password = os.environ["MONGO_ROOT_PASSWORD"]
    port = os.getenv("MONGO_PORT", "27017")
    client = MongoClient(f"mongodb://{username}:{password}@127.0.0.1:{port}/?authSource=admin")
    try:
        client.admin.command("ping")
        names = client[os.environ["MONGO_DATABASE"]].list_collection_names()
        if "raw_events" not in names:
            raise RuntimeError("MongoDB init collections are missing")
    finally:
        client.close()


def check_neo4j() -> None:
    driver = GraphDatabase.driver(
        f"bolt://127.0.0.1:{os.getenv('NEO4J_BOLT_PORT', '7687')}",
        auth=(os.getenv("NEO4J_USERNAME", "neo4j"), os.environ["NEO4J_PASSWORD"]),
    )
    try:
        driver.verify_connectivity()
        with driver.session() as session:
            session.run("RETURN 1 AS ok").single(strict=True)
    finally:
        driver.close()


def check_mqtt() -> None:
    received = threading.Event()
    token = str(uuid.uuid4())
    topic = "system/phase1-test"

    def on_connect(client, userdata, flags, reason_code, properties):
        if reason_code != 0:
            raise RuntimeError(f"MQTT connection failed: {reason_code}")
        client.subscribe(topic, qos=1)
        client.publish(topic, token, qos=1)

    def on_message(client, userdata, message):
        if message.payload.decode("utf-8") == token:
            received.set()

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"phase1-check-{token[:8]}")
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(os.getenv("MQTT_HOST", "localhost"), int(os.getenv("MQTT_PORT", "1883")), 30)
    client.loop_start()
    try:
        if not received.wait(timeout=8):
            raise RuntimeError("MQTT test message was not received")
    finally:
        client.loop_stop()
        client.disconnect()


def main() -> None:
    retry("MariaDB connection and schema", check_mariadb)
    retry("MongoDB connection and indexes", check_mongodb)
    retry("Neo4j connection", check_neo4j)
    retry("MQTT publish/subscribe", check_mqtt, attempts=5, delay=1)
    print("\nPhase 1 infrastructure is ready.")


if __name__ == "__main__":
    main()
