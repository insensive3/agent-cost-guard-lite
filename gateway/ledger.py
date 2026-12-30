"""Lightweight SQLite WAL Token & Cost ledger (MIT Starter)."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict


class TokenLedger:
    def __init__(self, db_path: str = "data/ledger.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=5.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS token_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    date_utc TEXT NOT NULL,
                    task_id TEXT NOT NULL,
                    tier TEXT NOT NULL,
                    model TEXT NOT NULL,
                    prompt_tokens INTEGER NOT NULL,
                    cached_tokens INTEGER NOT NULL,
                    completion_tokens INTEGER NOT NULL,
                    cost_usd REAL NOT NULL,
                    latency_ms INTEGER NOT NULL
                )
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_lite_date ON token_events(date_utc)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_lite_task ON token_events(task_id)")

    @staticmethod
    def compute_cost_usd(
        model_cfg: Dict[str, Any],
        prompt_tokens: int,
        cached_tokens: int,
        completion_tokens: int,
    ) -> float:
        billable_input = max(prompt_tokens - cached_tokens, 0)
        input_rate = float(model_cfg.get("input_per_1m_usd", 0.0))
        cached_rate = float(model_cfg.get("cached_input_per_1m_usd", input_rate))
        output_rate = float(model_cfg.get("output_per_1m_usd", 0.0))
        cost = (
            (billable_input / 1_000_000) * input_rate
            + (cached_tokens / 1_000_000) * cached_rate
            + (completion_tokens / 1_000_000) * output_rate
        )
        return round(cost, 8)

    def record(
        self,
        *,
        task_id: str,
        tier: str,
        model: str,
        prompt_tokens: int,
        cached_tokens: int,
        completion_tokens: int,
        cost_usd: float,
        latency_ms: int,
    ) -> None:
        now = datetime.now(timezone.utc)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO token_events (
                    created_at, date_utc, task_id, tier, model,
                    prompt_tokens, cached_tokens, completion_tokens,
                    cost_usd, latency_ms
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    now.isoformat(),
                    now.strftime("%Y-%m-%d"),
                    task_id,
                    tier,
                    model,
                    prompt_tokens,
                    cached_tokens,
                    completion_tokens,
                    cost_usd,
                    latency_ms,
                ),
            )

    def get_summary(self) -> Dict[str, Any]:
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        with self._connect() as conn:
            totals = conn.execute(
                """
                SELECT
                    COUNT(*) AS total_requests,
                    COALESCE(SUM(prompt_tokens), 0) AS total_prompt_tokens,
                    COALESCE(SUM(cached_tokens), 0) AS total_cached_tokens,
                    COALESCE(SUM(completion_tokens), 0) AS total_completion_tokens,
                    COALESCE(SUM(cost_usd), 0.0) AS total_cost_usd,
                    COALESCE(AVG(latency_ms), 0.0) AS avg_latency_ms
                FROM token_events
                WHERE date_utc = ?
                """,
                (today,),
            ).fetchone()

            by_model = conn.execute(
                """
                SELECT model, tier, COUNT(*) AS requests, COALESCE(SUM(cost_usd), 0.0) AS cost_usd
                FROM token_events
                WHERE date_utc = ?
                GROUP BY model, tier
                ORDER BY cost_usd DESC
                """,
                (today,),
            ).fetchall()

        return {
            "date_utc": today,
            "summary": dict(totals) if totals else {},
            "by_model": [dict(r) for r in by_model],
        }
