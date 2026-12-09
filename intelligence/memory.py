import sqlite3
from pathlib import Path
from datetime import datetime, timezone


class MemoryStore:
    def __init__(self, database_path=None):
        project_root = Path(__file__).resolve().parent.parent

        self.database_path = Path(
            database_path or project_root / "data" / "memory" / "jarvis_memory.db"
        )

        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize_database()

    def _connect(self):
        connection = sqlite3.connect(self.database_path, timeout=10)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize_database(self):
        with self._connect() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    memory_key TEXT NOT NULL UNIQUE COLLATE NOCASE,
                    memory_value TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)

    def save(self, key, value):
        key = str(key).strip()
        value = str(value).strip()

        if not key or not value:
            return False

        now = datetime.now(timezone.utc).isoformat()

        with self._connect() as connection:
            connection.execute("""
                INSERT INTO memories
                    (memory_key, memory_value, created_at, updated_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(memory_key) DO UPDATE SET
                    memory_value = excluded.memory_value,
                    updated_at = excluded.updated_at
            """, (key, value, now, now))

        return True

    def get(self, key):
        with self._connect() as connection:
            row = connection.execute(
                "SELECT memory_value FROM memories WHERE memory_key = ?",
                (str(key).strip(),)
            ).fetchone()

        return row["memory_value"] if row else None

    def search(self, query, limit=10):
        query = str(query).strip()

        if not query:
            return []

        pattern = f"%{query}%"

        with self._connect() as connection:
            rows = connection.execute("""
                SELECT memory_key, memory_value, updated_at
                FROM memories
                WHERE memory_key LIKE ? OR memory_value LIKE ?
                ORDER BY updated_at DESC
                LIMIT ?
            """, (pattern, pattern, max(1, min(int(limit), 50)))).fetchall()

        return [dict(row) for row in rows]

    def forget(self, key):
        with self._connect() as connection:
            cursor = connection.execute(
                "DELETE FROM memories WHERE memory_key = ?",
                (str(key).strip(),)
            )

        return cursor.rowcount > 0

    def get_all(self, limit=100):
        with self._connect() as connection:
            rows = connection.execute("""
                SELECT memory_key, memory_value, updated_at
                FROM memories
                ORDER BY updated_at DESC
                LIMIT ?
            """, (max(1, min(int(limit), 500)),)).fetchall()

        return [dict(row) for row in rows]
