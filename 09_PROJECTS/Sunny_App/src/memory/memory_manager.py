

import sqlite3
from pathlib import Path
from datetime import datetime
from contextlib import contextmanager


class MemoryManager:
    def __init__(self, database_path=None):
        if database_path is None:
            project_root = Path(__file__).resolve().parents[4]
            database_path = (
                project_root / "12_BACKUPS" / "sunny_memory.db"
            )

        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.initialize_database()

    @contextmanager
    def connect(self):
        connection = sqlite3.connect(self.database_path)

        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def initialize_database(self):
        with self.connect() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    content TEXT NOT NULL,
                    category TEXT DEFAULT 'general',
                    created_at TEXT NOT NULL
                )
            """)

            connection.execute("""
                CREATE TABLE IF NOT EXISTS memory_candidates (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    content TEXT NOT NULL,
                    category TEXT DEFAULT 'general',
                    created_at TEXT NOT NULL
                )
            """)

    def save(self, content, category="general"):
        content = content.strip()

        if not content:
            return False

        with self.connect() as connection:
            connection.execute(
                """
                INSERT INTO memories (content, category, created_at)
                VALUES (?, ?, ?)
                """,
                (
                    content,
                    category,
                    datetime.now().isoformat(timespec="seconds")
                )
            )

        return True

    def get_all(self):
        with self.connect() as connection:
            rows = connection.execute(
                """
                SELECT id, content, category, created_at
                FROM memories
                ORDER BY id DESC
                """
            ).fetchall()

        return [
            {
                "id": row[0],
                "content": row[1],
                "category": row[2],
                "created_at": row[3]
            }
            for row in rows
        ]

    def search(self, keyword):
        keyword = keyword.strip()

        if not keyword:
            return []

        with self.connect() as connection:
            rows = connection.execute(
                """
                SELECT id, content, category, created_at
                FROM memories
                WHERE content LIKE ?
                ORDER BY id DESC
                """,
                (f"%{keyword}%",)
            ).fetchall()

        return [
            {
                "id": row[0],
                "content": row[1],
                "category": row[2],
                "created_at": row[3]
            }
            for row in rows
        ]

    def delete(self, memory_id):
        with self.connect() as connection:
            cursor = connection.execute(
                "DELETE FROM memories WHERE id = ?",
                (memory_id,)
            )
            deleted = cursor.rowcount > 0

        return deleted

    def clear(self):
        with self.connect() as connection:
            connection.execute("DELETE FROM memories")

    def save_candidate(self, content, category="general"):
        content = content.strip()
        if not content:
            return False

        with self.connect() as connection:
            connection.execute(
                """
                INSERT INTO memory_candidates (content, category, created_at)
                VALUES (?, ?, ?)
                """,
                (content, category, datetime.now().isoformat(timespec="seconds"))
            )
        return True

    def get_candidates(self):
        with self.connect() as connection:
            rows = connection.execute(
                """
                SELECT id, content, category, created_at
                FROM memory_candidates ORDER BY id DESC
                """
            ).fetchall()

        return [
            {"id": r[0], "content": r[1], "category": r[2], "created_at": r[3]}
            for r in rows
        ]

    def approve_candidate(self, candidate_id):
        with self.connect() as connection:
            row = connection.execute(
                "SELECT content, category FROM memory_candidates WHERE id = ?",
                (candidate_id,)
            ).fetchone()

            if row is None:
                return False

            connection.execute(
                """
                INSERT INTO memories (content, category, created_at)
                VALUES (?, ?, ?)
                """,
                (row[0], row[1], datetime.now().isoformat(timespec="seconds"))
            )
            connection.execute(
                "DELETE FROM memory_candidates WHERE id = ?",
                (candidate_id,)
            )

        return True

    def reject_candidate(self, candidate_id):
        with self.connect() as connection:
            cursor = connection.execute(
                "DELETE FROM memory_candidates WHERE id = ?",
                (candidate_id,)
            )
        return cursor.rowcount > 0

