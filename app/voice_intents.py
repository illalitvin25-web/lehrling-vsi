"""M10 — keyword intents for Web Speech fallback (Dev B)."""

from __future__ import annotations

from typing import Any


def _norm(text: str) -> str:
    return " ".join((text or "").lower().strip().split())


def handle(text: str, mode: str | None = None) -> dict[str, Any]:
    """
    Map free text to a tools.py call.
    Returns {"name": str, "args": dict} or {"name": None, "say": str}.
    """
    t = _norm(text)
    mode = mode or "idle"

    if any(w in t for w in ("undo", "rückgängig", "rollback")):
        return {"name": "undo_last", "args": {}}

    if any(w in t for w in ("why", "explain", "warum")):
        return {"name": "explain", "args": {}}

    yes = any(w in t.split() for w in ("yes", "approve", "confirm", "ok", "okay", "ja", "annehmen")) or t in {
        "y",
        "да",
    }
    no = any(w in t.split() for w in ("no", "reject", "deny", "nein", "ablehnen")) or "don't" in t

    if mode == "deciding":
        if yes:
            return {"name": "decide", "args": {"approve": True}}
        if no:
            return {"name": "decide", "args": {"approve": False}}

    if mode == "confirming_rule":
        if yes:
            return {"name": "confirm_rule", "args": {"approve": True}}
        if no:
            return {"name": "confirm_rule", "args": {"approve": False}}

    if mode == "answering":
        return {"name": "answer_question", "args": {"text": text}}

    if mode == "teaching":
        return {"name": "teach", "args": {"text": text}}

    if mode == "idle" and "rule" in t:
        return {"name": "add_rule", "args": {"text": text}}

    if yes and mode == "idle":
        return {"name": "decide", "args": {"approve": True}}
    if no and mode == "idle":
        return {"name": "decide", "args": {"approve": False}}

    return {
        "name": None,
        "say": "I did not catch a command. Try approve, reject, why, undo, or state a rule.",
        "args": {},
    }
