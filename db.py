"""
iot-weather-node / db.py
SQLite storage for weather readings and alert log.
"""
import sqlite3, os

DB_PATH = os.path.join(os.path.dirname(__file__), "weather.db")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_conn() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS readings (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            node_id     TEXT NOT NULL,
            timestamp   TEXT NOT NULL,
            temperature REAL,
            humidity    REAL,
            pressure    REAL,
            heat_index  REAL
        );
        CREATE TABLE IF NOT EXISTS alerts (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            node_id     TEXT NOT NULL,
            alert_type  TEXT NOT NULL,
            value       REAL,
            message     TEXT,
            triggered_at TEXT DEFAULT (datetime('now'))
        );
        CREATE INDEX IF NOT EXISTS idx_readings_node
            ON readings(node_id, timestamp);
        """)


def save_reading(r: dict):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO readings (node_id,timestamp,temperature,humidity,pressure,heat_index) "
            "VALUES (:node_id,:timestamp,:temperature,:humidity,:pressure,:heat_index)", r
        )


def save_alert(node_id: str, alert_type: str, value: float, message: str):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO alerts (node_id,alert_type,value,message) VALUES (?,?,?,?)",
            (node_id, alert_type, value, message)
        )


def get_latest(n: int = 40) -> list:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM readings ORDER BY id DESC LIMIT ?", (n,)
        ).fetchall()
        return [dict(r) for r in reversed(rows)]


def get_node_latest(node_id: str) -> dict | None:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM readings WHERE node_id=? ORDER BY id DESC LIMIT 1",
            (node_id,)
        ).fetchone()
        return dict(row) if row else None


def get_stats(node_id: str, hours: int = 24) -> dict:
    with get_conn() as conn:
        row = conn.execute("""
            SELECT
                COUNT(*)        AS count,
                ROUND(AVG(temperature),1) AS avg_temp,
                ROUND(MIN(temperature),1) AS min_temp,
                ROUND(MAX(temperature),1) AS max_temp,
                ROUND(AVG(humidity),1)    AS avg_hum,
                ROUND(AVG(pressure),1)    AS avg_pres
            FROM readings
            WHERE node_id=?
              AND timestamp >= datetime('now', ? || ' hours')
        """, (node_id, -hours)).fetchone()
        return dict(row) if row else {}


def get_recent_alerts(limit: int = 10) -> list:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM alerts ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]
