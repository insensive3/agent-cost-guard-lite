"""Unit tests for Agent Cost Guard Lite (MIT) and Open-Core boundary check."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from gateway.ledger import TokenLedger
from gateway.router import select_route

SAMPLE_CFG = {
    "tiers": {
        "light": {"primary": "gpt-4o-mini", "fallback": "gemini-2.5-flash", "max_prompt_chars": 1200},
        "standard": {"primary": "gemini-2.5-flash", "fallback": "gpt-4o-mini", "max_prompt_chars": 8000},
        "frontier": {
            "primary": "gpt-4o",
            "fallback": "gemini-2.5-flash",
            "trigger_keywords": ["architecture", "root cause", "架构"],
        },
    },
    "models": {
        "gpt-4o-mini": {"input_per_1m_usd": 0.15, "cached_input_per_1m_usd": 0.075, "output_per_1m_usd": 0.60},
        "gemini-2.5-flash": {"input_per_1m_usd": 0.15, "cached_input_per_1m_usd": 0.0375, "output_per_1m_usd": 0.60},
        "gpt-4o": {"input_per_1m_usd": 2.50, "cached_input_per_1m_usd": 1.25, "output_per_1m_usd": 10.00},
    },
}


class TestAgentCostGuardLite(unittest.TestCase):
    def test_three_tier_routing(self) -> None:
        d_light = select_route([{"role": "user", "content": "Classify ticket"}], "auto", SAMPLE_CFG)
        self.assertEqual((d_light.tier, d_light.model), ("light", "gpt-4o-mini"))

        d_std = select_route([{"role": "user", "content": "x" * 2000}], "auto", SAMPLE_CFG)
        self.assertEqual((d_std.tier, d_std.model), ("standard", "gemini-2.5-flash"))

        d_front = select_route([{"role": "user", "content": "Perform root cause analysis"}], "auto", SAMPLE_CFG)
        self.assertEqual((d_front.tier, d_front.model), ("frontier", "gpt-4o"))

        d_explicit = select_route([{"role": "user", "content": "Hi"}], "gpt-4o", SAMPLE_CFG)
        self.assertEqual((d_explicit.tier, d_explicit.model), ("explicit", "gpt-4o"))

    def test_sqlite_ledger_and_cost_math(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            ledger = TokenLedger(db_path=str(Path(td) / "lite.db"))
            cost = ledger.compute_cost_usd(
                SAMPLE_CFG["models"]["gpt-4o-mini"],
                prompt_tokens=1_000_000,
                cached_tokens=500_000,
                completion_tokens=100_000,
            )
            self.assertAlmostEqual(cost, 0.075 + 0.0375 + 0.06, places=6)
            ledger.record(
                task_id="t-1", tier="light", model="gpt-4o-mini",
                prompt_tokens=400, cached_tokens=160, completion_tokens=50,
                cost_usd=0.000078, latency_ms=22,
            )
            summary = ledger.get_summary()
            self.assertEqual(summary["summary"]["total_requests"], 1)
            self.assertEqual(len(summary["by_model"]), 1)

    def test_open_core_boundary_clean(self) -> None:
        """Ensure paid Pro/Enterprise modules are not accidentally shipped in the MIT Lite repo."""
        for forbidden in [
            "gateway/judge.py",
            "gateway/hitl.py",
            "gateway/pii_middleware.py",
            "gateway/providers.py",
            "gateway/dashboard.html",
            "deploy/sql/schema_postgres.sql",
        ]:
            self.assertFalse((REPO_ROOT / forbidden).exists(), f"Paid file leaked into Lite repo: {forbidden}")


if __name__ == "__main__":
    unittest.main()
