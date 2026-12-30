"""Basic 3-tier complexity-based multi-model router (MIT Starter)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional


@dataclass(frozen=True)
class RouteDecision:
    tier: str
    model: str
    fallback_model: Optional[str]
    reason: str


def extract_prompt_text(messages: List[Dict[str, Any]]) -> str:
    parts: List[str] = []
    for msg in messages:
        content = msg.get("content", "")
        if isinstance(content, str):
            parts.append(content)
    return "\n".join(parts)


def select_route(
    messages: List[Dict[str, Any]],
    requested_model: Optional[str],
    config: Dict[str, Any],
) -> RouteDecision:
    """Select target model tier based on explicit override, keywords, and prompt length."""
    models = config.get("models", {})
    tiers = config.get("tiers", {})

    if requested_model and requested_model != "auto" and requested_model in models:
        return RouteDecision(
            tier="explicit",
            model=requested_model,
            fallback_model=None,
            reason="Explicit model requested by caller",
        )

    prompt_text = extract_prompt_text(messages)
    prompt_lower = prompt_text.lower()
    char_len = len(prompt_text)

    frontier_cfg = tiers.get("frontier", {})
    for kw in frontier_cfg.get("trigger_keywords", []):
        if kw.lower() in prompt_lower:
            return RouteDecision(
                tier="frontier",
                model=frontier_cfg["primary"],
                fallback_model=frontier_cfg.get("fallback"),
                reason=f"Matched frontier keyword: {kw}",
            )

    light_cfg = tiers.get("light", {})
    if char_len <= int(light_cfg.get("max_prompt_chars", 1200)):
        return RouteDecision(
            tier="light",
            model=light_cfg["primary"],
            fallback_model=light_cfg.get("fallback"),
            reason=f"Short prompt ({char_len} chars) routed to light tier",
        )

    standard_cfg = tiers.get("standard", {})
    if char_len <= int(standard_cfg.get("max_prompt_chars", 8000)):
        return RouteDecision(
            tier="standard",
            model=standard_cfg["primary"],
            fallback_model=standard_cfg.get("fallback"),
            reason=f"Medium prompt ({char_len} chars) routed to standard tier",
        )

    return RouteDecision(
        tier="frontier",
        model=frontier_cfg["primary"],
        fallback_model=frontier_cfg.get("fallback"),
        reason=f"Long context ({char_len} chars) escalated to frontier tier",
    )
