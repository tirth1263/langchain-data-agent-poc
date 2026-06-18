"""Load local CSV files into an in-memory SQLite database."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd


DATA_DIR = Path(__file__).resolve().parent / "data"

TABLE_FILES = {
    "customers": "customers.csv",
    "products": "products.csv",
    "orders": "orders.csv",
    "support_tickets": "support_tickets.csv",
}


def load_sample_database(data_dir: Path | None = None) -> sqlite3.Connection:
    """Load the bundled CSVs into an in-memory SQLite connection."""

    source_dir = data_dir or DATA_DIR
    conn = sqlite3.connect(":memory:", check_same_thread=False)

    for table_name, file_name in TABLE_FILES.items():
        csv_path = source_dir / file_name
        frame = pd.read_csv(csv_path)
        frame.to_sql(table_name, conn, if_exists="replace", index=False)

    _create_indexes(conn)
    return conn


def _create_indexes(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE INDEX IF NOT EXISTS idx_orders_customer ON orders(customer_id);
        CREATE INDEX IF NOT EXISTS idx_orders_product ON orders(product_id);
        CREATE INDEX IF NOT EXISTS idx_tickets_customer ON support_tickets(customer_id);
        CREATE INDEX IF NOT EXISTS idx_tickets_status ON support_tickets(status);
        """
    )


def run_query(conn: sqlite3.Connection, sql: str) -> pd.DataFrame:
    """Execute a validated read-only SQL query and return a DataFrame."""

    return pd.read_sql_query(sql, conn)


def database_preview(conn: sqlite3.Connection) -> dict[str, int]:
    """Return row counts for quick diagnostics."""

    counts: dict[str, int] = {}
    for table_name in TABLE_FILES:
        counts[table_name] = int(conn.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0])
    return counts

