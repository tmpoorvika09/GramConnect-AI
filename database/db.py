import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_FILE = BASE_DIR / "gramconnect.db"


def get_db():
    conn = sqlite3.connect(DATABASE_FILE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db()

    conn.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE,
        phone TEXT,
        password_hash TEXT NOT NULL,
        role TEXT DEFAULT 'citizen',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS complaints (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tracking_code TEXT NOT NULL UNIQUE,
        user_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        category TEXT NOT NULL,
        description TEXT NOT NULL,
        village TEXT NOT NULL,
        gram_panchayat TEXT NOT NULL,
        ward TEXT,
        landmark TEXT,
        priority TEXT DEFAULT 'Medium',
        assigned_department TEXT,
        status TEXT DEFAULT 'Submitted',
        ai_summary TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
            ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS complaint_photos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        complaint_id INTEGER NOT NULL,
        filename TEXT NOT NULL,
        FOREIGN KEY (complaint_id) REFERENCES complaints(id)
            ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS complaint_updates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        complaint_id INTEGER NOT NULL,
        status TEXT NOT NULL,
        message TEXT NOT NULL,
        updated_by INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (complaint_id) REFERENCES complaints(id)
            ON DELETE CASCADE,
        FOREIGN KEY (updated_by) REFERENCES users(id)
            ON DELETE SET NULL
    );
    CREATE TABLE IF NOT EXISTS official_replies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    complaint_id INTEGER NOT NULL,
    official_id INTEGER,
    message TEXT NOT NULL,
    image_filename TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (complaint_id) REFERENCES complaints(id)
        ON DELETE CASCADE,

    FOREIGN KEY (official_id) REFERENCES users(id)
        ON DELETE SET NULL
 );
    CREATE TRIGGER IF NOT EXISTS update_complaint_timestamp
    AFTER UPDATE ON complaints
    FOR EACH ROW
    BEGIN
        UPDATE complaints
        SET updated_at = CURRENT_TIMESTAMP
        WHERE id = OLD.id;
    END;
    """)

    conn.commit()
    conn.close()

    print("GramConnect SQLite database initialized!")