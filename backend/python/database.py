"""SQLite persistence for local users, sessions, login throttles, and simulation runs."""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator, Sequence

from store import DEFAULT_MAX_RUNS, InMemoryRunStore


ROOT = Path(__file__).resolve().parent
DEFAULT_DATABASE_PATH = ROOT / "data" / "hanoi_city_os.sqlite3"


class SQLiteDatabase:
    """Small local database shared by auth and the persistent run-store API."""

    def __init__(
        self,
        path: str | Path | None = None,
        *,
        max_runs: int = DEFAULT_MAX_RUNS,
    ) -> None:
        configured_path = path or os.environ.get(
            "HCOS_DATABASE_PATH", str(DEFAULT_DATABASE_PATH)
        )
        self.path = Path(configured_path)
        if max_runs <= 0:
            raise ValueError("max_runs must be positive.")
        self.max_runs = max_runs
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.path, timeout=5.0)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 5000")
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _initialize(self) -> None:
        with self._connection() as connection:
            connection.execute("PRAGMA journal_mode = WAL")
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                    display_name TEXT NOT NULL,
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL DEFAULT 'viewer'
                        CHECK (role IN ('viewer', 'analyst', 'planner', 'admin')),
                    is_active INTEGER NOT NULL DEFAULT 1
                        CHECK (is_active IN (0, 1)),
                    created_at_utc TEXT NOT NULL,
                    last_login_at_utc TEXT
                );

                CREATE TABLE IF NOT EXISTS sessions (
                    token_hash TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    created_at INTEGER NOT NULL,
                    expires_at INTEGER NOT NULL
                );
                CREATE INDEX IF NOT EXISTS ix_sessions_user_id ON sessions(user_id);
                CREATE INDEX IF NOT EXISTS ix_sessions_expires_at ON sessions(expires_at);

                CREATE TABLE IF NOT EXISTS login_attempts (
                    subject_hash TEXT PRIMARY KEY,
                    window_started_at INTEGER NOT NULL,
                    failed_count INTEGER NOT NULL
                );
                CREATE INDEX IF NOT EXISTS ix_login_attempts_window
                    ON login_attempts(window_started_at);

                CREATE TABLE IF NOT EXISTS simulation_runs (
                    owner_user_id TEXT NOT NULL
                        REFERENCES users(id) ON DELETE CASCADE,
                    run_id TEXT NOT NULL,
                    created_at_utc TEXT NOT NULL,
                    result_json TEXT NOT NULL,
                    PRIMARY KEY (owner_user_id, run_id)
                );
                CREATE INDEX IF NOT EXISTS ix_simulation_runs_owner_created_at
                    ON simulation_runs(owner_user_id, created_at_utc);
                """
            )

    @staticmethod
    def _user_record(row: sqlite3.Row | None) -> dict[str, Any] | None:
        if row is None:
            return None
        return {
            "id": row["id"],
            "email": row["email"],
            "display_name": row["display_name"],
            "role": row["role"],
        }

    def create_user(
        self,
        *,
        user_id: str,
        email: str,
        display_name: str,
        password_hash: str,
        created_at_utc: str,
    ) -> dict[str, Any]:
        with self._connection() as connection:
            try:
                connection.execute(
                    """
                    INSERT INTO users
                        (id, email, display_name, password_hash, created_at_utc)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (user_id, email, display_name, password_hash, created_at_utc),
                )
            except sqlite3.IntegrityError as error:
                if "users.email" in str(error).lower() or "unique" in str(error).lower():
                    raise ValueError("An account with this email already exists.") from error
                raise
            row = connection.execute(
                "SELECT id, email, display_name, role FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
        user = self._user_record(row)
        if user is None:
            raise RuntimeError("The newly created user could not be read.")
        return user

    def get_user_by_email(self, email: str) -> dict[str, Any] | None:
        with self._connection() as connection:
            row = connection.execute(
                """
                SELECT id, email, display_name, password_hash, role, is_active
                FROM users WHERE email = ? COLLATE NOCASE
                """,
                (email,),
            ).fetchone()
        if row is None:
            return None
        return {
            "id": row["id"],
            "email": row["email"],
            "display_name": row["display_name"],
            "password_hash": row["password_hash"],
            "role": row["role"],
            "is_active": bool(row["is_active"]),
        }

    def update_last_login(self, user_id: str, logged_in_at_utc: str) -> None:
        with self._connection() as connection:
            connection.execute(
                "UPDATE users SET last_login_at_utc = ? WHERE id = ? AND is_active = 1",
                (logged_in_at_utc, user_id),
            )

    def create_session(
        self, token_hash: str, user_id: str, created_at: int, expires_at: int
    ) -> None:
        with self._connection() as connection:
            connection.execute(
                """
                INSERT INTO sessions (token_hash, user_id, created_at, expires_at)
                SELECT ?, id, ?, ? FROM users WHERE id = ? AND is_active = 1
                """,
                (token_hash, created_at, expires_at, user_id),
            )

    def get_user_for_session(
        self, token_hash: str, now: int
    ) -> dict[str, Any] | None:
        with self._connection() as connection:
            row = connection.execute(
                """
                SELECT users.id, users.email, users.display_name, users.role
                FROM sessions
                JOIN users ON users.id = sessions.user_id
                WHERE sessions.token_hash = ?
                  AND sessions.expires_at > ?
                  AND users.is_active = 1
                """,
                (token_hash, now),
            ).fetchone()
        return self._user_record(row)

    def revoke_session(self, token_hash: str) -> None:
        with self._connection() as connection:
            connection.execute(
                "DELETE FROM sessions WHERE token_hash = ?", (token_hash,)
            )

    def login_retry_after(
        self,
        subject_hashes: Sequence[str],
        *,
        now: int,
        window_seconds: int,
        max_failures: int,
    ) -> int:
        if not subject_hashes:
            return 0
        placeholders = ",".join("?" for _ in subject_hashes)
        with self._connection() as connection:
            rows = connection.execute(
                f"""
                SELECT window_started_at, failed_count
                FROM login_attempts WHERE subject_hash IN ({placeholders})
                """,
                tuple(subject_hashes),
            ).fetchall()
        return max(
            (
                max(0, window_seconds - (now - row["window_started_at"]))
                for row in rows
                if row["failed_count"] >= max_failures
                and now - row["window_started_at"] < window_seconds
            ),
            default=0,
        )

    def reserve_login_attempt(
        self,
        subject_hashes: Sequence[str],
        *,
        now: int,
        window_seconds: int,
        max_failures: int,
    ) -> int:
        if not subject_hashes:
            return 0
        retry_after = 0
        with self._connection() as connection:
            connection.execute(
                "DELETE FROM login_attempts WHERE window_started_at <= ?",
                (now - window_seconds,),
            )
            rows = {
                row["subject_hash"]: row
                for row in connection.execute(
                    f"""
                    SELECT subject_hash, window_started_at, failed_count
                    FROM login_attempts
                    WHERE subject_hash IN ({",".join("?" for _ in subject_hashes)})
                    """,
                    tuple(subject_hashes),
                ).fetchall()
            }
            for row in rows.values():
                if row["failed_count"] >= max_failures:
                    retry_after = max(
                        retry_after,
                        window_seconds - (now - row["window_started_at"]),
                    )
            if retry_after:
                return retry_after

            for subject_hash in subject_hashes:
                row = rows.get(subject_hash)
                if row is None:
                    connection.execute(
                        """
                        INSERT INTO login_attempts
                            (subject_hash, window_started_at, failed_count)
                        VALUES (?, ?, 1)
                        """,
                        (subject_hash, now),
                    )
                else:
                    connection.execute(
                        """
                        UPDATE login_attempts
                        SET failed_count = failed_count + 1
                        WHERE subject_hash = ?
                        """,
                        (subject_hash,),
                    )
        return retry_after

    def clear_login_failures(self, subject_hashes: Sequence[str]) -> None:
        if not subject_hashes:
            return
        placeholders = ",".join("?" for _ in subject_hashes)
        with self._connection() as connection:
            connection.execute(
                f"DELETE FROM login_attempts WHERE subject_hash IN ({placeholders})",
                tuple(subject_hashes),
            )

    def save(
        self, simulation_result: dict[str, Any], owner_user_id: str
    ) -> dict[str, Any]:
        run_id = simulation_result["baseline"]["run_id"]
        created_at_utc = (
            datetime.now(timezone.utc)
            .isoformat(timespec="seconds")
            .replace("+00:00", "Z")
        )
        result_json = json.dumps(
            simulation_result,
            ensure_ascii=False,
            separators=(",", ":"),
            allow_nan=False,
        )
        with self._connection() as connection:
            connection.execute(
                """
                INSERT INTO simulation_runs
                    (owner_user_id, run_id, created_at_utc, result_json)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(owner_user_id, run_id) DO UPDATE SET
                    created_at_utc = excluded.created_at_utc,
                    result_json = excluded.result_json
                """,
                (owner_user_id, run_id, created_at_utc, result_json),
            )
            connection.execute(
                """
                DELETE FROM simulation_runs
                WHERE owner_user_id = ? AND run_id IN (
                    SELECT run_id FROM simulation_runs
                    WHERE owner_user_id = ?
                    ORDER BY created_at_utc DESC, rowid DESC
                    LIMIT -1 OFFSET ?
                )
                """,
                (owner_user_id, owner_user_id, self.max_runs),
            )
        return InMemoryRunStore._summarize(
            {
                "run_id": run_id,
                "created_at_utc": created_at_utc,
                "result": simulation_result,
            }
        )

    def get(
        self, run_id: str, owner_user_id: str
    ) -> dict[str, Any] | None:
        with self._connection() as connection:
            row = connection.execute(
                """
                SELECT run_id, created_at_utc, result_json
                FROM simulation_runs
                WHERE run_id = ? AND owner_user_id = ?
                """,
                (run_id, owner_user_id),
            ).fetchone()
        if row is None:
            return None
        return {
            "run_id": row["run_id"],
            "created_at_utc": row["created_at_utc"],
            "result": json.loads(row["result_json"]),
        }

    def list_summaries(
        self, limit: int = 20, owner_user_id: str | None = None
    ) -> list[dict[str, Any]]:
        bounded_limit = max(1, min(int(limit), self.max_runs))
        with self._connection() as connection:
            if owner_user_id is None:
                rows = connection.execute(
                    """
                    SELECT run_id, created_at_utc, result_json
                    FROM simulation_runs
                    ORDER BY created_at_utc DESC, rowid DESC
                    LIMIT ?
                    """,
                    (bounded_limit,),
                ).fetchall()
            else:
                rows = connection.execute(
                    """
                    SELECT run_id, created_at_utc, result_json
                    FROM simulation_runs
                    WHERE owner_user_id = ?
                    ORDER BY created_at_utc DESC, rowid DESC
                    LIMIT ?
                    """,
                    (owner_user_id, bounded_limit),
                ).fetchall()
        return [
            InMemoryRunStore._summarize(
                {
                    "run_id": row["run_id"],
                    "created_at_utc": row["created_at_utc"],
                    "result": json.loads(row["result_json"]),
                }
            )
            for row in rows
        ]

    def count(self, owner_user_id: str | None = None) -> int:
        with self._connection() as connection:
            if owner_user_id is None:
                row = connection.execute(
                    "SELECT COUNT(*) AS count FROM simulation_runs"
                ).fetchone()
            else:
                row = connection.execute(
                    "SELECT COUNT(*) AS count FROM simulation_runs WHERE owner_user_id = ?",
                    (owner_user_id,),
                ).fetchone()
        return int(row["count"])

    @staticmethod
    def token_hash(token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()
