import sqlite3
import re
from pathlib import Path
from datetime import datetime
from contextlib import contextmanager


class ConversationManager:
    def __init__(self, database_path=None):
        if database_path is None:
            project_root = Path(__file__).resolve().parents[4]
            database_path = project_root / "12_BACKUPS" / "sunny_memory.db"

        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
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
                CREATE TABLE IF NOT EXISTS conversations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL DEFAULT 'Nueva conversación',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            connection.execute("""
                CREATE TABLE IF NOT EXISTS conversation_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id INTEGER NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (conversation_id)
                        REFERENCES conversations(id) ON DELETE CASCADE
                )
            """)

    def create_conversation(self, title="Nueva conversación"):
        now = datetime.now().isoformat(timespec="seconds")
        with self.connect() as connection:
            cursor = connection.execute(
                """INSERT INTO conversations (title, created_at, updated_at)
                   VALUES (?, ?, ?)""",
                (title, now, now)
            )
            return cursor.lastrowid

    def add_message(self, conversation_id, role, content):
        content = content.strip()
        if not content:
            return False
        if role not in ("user", "assistant", "system"):
            raise ValueError("Rol de mensaje no válido.")

        now = datetime.now().isoformat(timespec="seconds")
        with self.connect() as connection:
            exists = connection.execute(
                "SELECT id FROM conversations WHERE id = ?",
                (conversation_id,)
            ).fetchone()
            if not exists:
                raise ValueError("La conversación no existe.")

            connection.execute(
                """INSERT INTO conversation_messages
                   (conversation_id, role, content, created_at)
                   VALUES (?, ?, ?, ?)""",
                (conversation_id, role, content, now)
            )

            if role == "user":
                connection.execute(
                    """UPDATE conversations SET title = ?, updated_at = ?
                       WHERE id = ? AND title = 'Nueva conversación'""",
                    (content[:50], now, conversation_id)
                )
            else:
                connection.execute(
                    "UPDATE conversations SET updated_at = ? WHERE id = ?",
                    (now, conversation_id)
                )
        return True

    def list_conversations(self):
        with self.connect() as connection:
            connection.row_factory = sqlite3.Row
            rows = connection.execute("""
                SELECT id, title, created_at, updated_at
                FROM conversations ORDER BY updated_at DESC, id DESC
            """).fetchall()
            return [dict(row) for row in rows]

    def get_messages(self, conversation_id):
        with self.connect() as connection:
            connection.row_factory = sqlite3.Row
            rows = connection.execute(
                """SELECT id, role, content, created_at
                   FROM conversation_messages
                   WHERE conversation_id = ? ORDER BY id ASC""",
                (conversation_id,)
            ).fetchall()
            return [dict(row) for row in rows]

    def delete_conversation(self, conversation_id):
        with self.connect() as connection:
            connection.execute("PRAGMA foreign_keys = ON")
            cursor = connection.execute(
                "DELETE FROM conversations WHERE id = ?",
                (conversation_id,)
            )
            return cursor.rowcount > 0


    def search_messages(self, query, limit=10, exclude_conversation_id=None):
        words = list(dict.fromkeys(
            re.findall(r"[a-zA-Z0-9??????????????]{3,}", query.lower())
        ))

        if not words:
            return []

        conditions = " OR ".join(
            "LOWER(m.content) LIKE ?" for _ in words
        )
        parameters = [f"%{word}%" for word in words]

        exclusion = ""
        if exclude_conversation_id is not None:
            exclusion = " AND m.conversation_id != ?"
            parameters.append(exclude_conversation_id)

        with self.connect() as connection:
            connection.row_factory = sqlite3.Row
            rows = connection.execute(
                f"""
                SELECT m.conversation_id, m.role, m.content,
                       m.created_at, c.title
                FROM conversation_messages m
                JOIN conversations c ON c.id = m.conversation_id
                WHERE ({conditions}){exclusion}
                ORDER BY m.id DESC
                LIMIT ?
                """,
                (*parameters, limit)
            ).fetchall()

            return [dict(row) for row in rows]
