"""Shared helpers for optional Dev A modules (logs, events, store, …)."""

from __future__ import annotations

import inspect
import logging
from typing import Any

_fallback = logging.getLogger("lehrling.dev_b")
if not _fallback.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(logging.Formatter("%(levelname)s %(message)s"))
    _fallback.addHandler(_handler)
    _fallback.setLevel(logging.INFO)


class _FallbackLog:
    """Matches `app.logs.log` until Dev A ships logs.py."""

    def info(self, component: str, event: str, msg: str = "", **data: Any) -> None:
        _fallback.info("[%s] %s %s %s", component, event, msg, {k: v for k, v in data.items() if k != "exc"})

    def warn(self, component: str, event: str, msg: str = "", **data: Any) -> None:
        _fallback.warning("[%s] %s %s %s", component, event, msg, data)

    def error(self, component: str, event: str, msg: str = "", **data: Any) -> None:
        exc = data.pop("exc", None)
        _fallback.error("[%s] %s %s %s", component, event, msg, data, exc_info=exc)


def get_log():
    try:
        from app.logs import log  # type: ignore

        return log
    except Exception:
        return _FallbackLog()


async def maybe_await(value: Any) -> Any:
    if inspect.isawaitable(value):
        return await value
    return value


async def emit(kind: str, text: str, *, speak: bool = False, **extra: Any) -> None:
    try:
        from app import events  # type: ignore

        fn = getattr(events, "emit", None)
        if fn is None:
            return
        result = fn(kind, text, speak=speak, **extra)
        await maybe_await(result)
    except Exception:
        get_log().warn("api", "emit.unavailable", f"events.emit failed for {kind}", kind=kind)
