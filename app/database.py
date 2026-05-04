import sqlite3
from pathlib import Path

DB_PATH = Path("data/event_os.db")


def get_connection():
    DB_PATH.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS events (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL,
            client_name TEXT NOT NULL,
            event_date  TEXT NOT NULL,
            budget      REAL DEFAULT 0,
            status      TEXT DEFAULT 'planning',
            notes       TEXT,
            created_at  TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS vendors (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL,
            category    TEXT NOT NULL,
            email       TEXT,
            phone       TEXT,
            event_id    INTEGER REFERENCES events(id) ON DELETE CASCADE,
            created_at  TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS contracts (
            id                      INTEGER PRIMARY KEY AUTOINCREMENT,
            vendor_id               INTEGER REFERENCES vendors(id) ON DELETE CASCADE,
            contract_text           TEXT,
            deposit_due_date        TEXT,
            final_payment_due       TEXT,
            cancellation_terms      TEXT,
            ai_risk_summary         TEXT,
            ai_risk_level           TEXT DEFAULT 'unknown',
            total_value             REAL DEFAULT 0,
            created_at              TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS payments (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            vendor_id   INTEGER REFERENCES vendors(id) ON DELETE CASCADE,
            amount      REAL NOT NULL,
            due_date    TEXT NOT NULL,
            paid_status TEXT DEFAULT 'unpaid',
            paid_date   TEXT,
            source      TEXT DEFAULT 'manual',
            notes       TEXT,
            created_at  TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS tasks (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            event_id    INTEGER REFERENCES events(id) ON DELETE CASCADE,
            title       TEXT NOT NULL,
            category    TEXT NOT NULL,
            deadline    TEXT,
            status      TEXT DEFAULT 'pending',
            priority    TEXT DEFAULT 'medium',
            notes       TEXT,
            created_at  TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS ai_summaries (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            event_id    INTEGER REFERENCES events(id) ON DELETE CASCADE,
            summary     TEXT NOT NULL,
            risk_flags  TEXT,
            generated_at TEXT DEFAULT (datetime('now'))
        );
    """)

    conn.commit()
    conn.close()
    print("✓ Database initialized")
