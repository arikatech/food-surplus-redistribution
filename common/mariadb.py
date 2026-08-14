"""MariaDB connection pool."""

from __future__ import annotations

import os

from dotenv import load_dotenv
from mysql.connector.pooling import MySQLConnectionPool

load_dotenv()

connection_pool = MySQLConnectionPool(
    pool_name="food-surplus-pool",
    pool_size=5,
    host=os.getenv("MARIADB_HOST", "localhost"),
    port=int(os.getenv("MARIADB_PORT", "3306")),
    database=os.getenv("MARIADB_DATABASE", "food_surplus"),
    user=os.environ["MARIADB_USER"],
    password=os.environ["MARIADB_PASSWORD"],
    autocommit=False,
)


def get_connection():
    """Return one MariaDB connection from the pool."""

    return connection_pool.get_connection()