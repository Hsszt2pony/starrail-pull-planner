from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from app.config import settings
from app.schemas import ProfilePayload


class ProfileStore:
    def __init__(self, db_path: Path | None = None) -> None:
        self.db_path = db_path or settings.db_file
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS profiles (
                    profile_id TEXT PRIMARY KEY,
                    payload_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def get_profile(self, profile_id: str = "default") -> ProfilePayload:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT payload_json FROM profiles WHERE profile_id = ?",
                (profile_id,),
            ).fetchone()
        if not row:
            return ProfilePayload(profile_id=profile_id)
        return ProfilePayload.model_validate_json(row[0])

    def save_profile(self, profile: ProfilePayload) -> ProfilePayload:
        now = datetime.now(timezone.utc).isoformat()
        payload_json = profile.model_dump_json()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO profiles (profile_id, payload_json, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(profile_id) DO UPDATE SET
                    payload_json = excluded.payload_json,
                    updated_at = excluded.updated_at
                """,
                (profile.profile_id, payload_json, now),
            )
            conn.commit()
        return profile
