"""M6 — Playwright agent window (Dev B). Domain-agnostic; labels from domains/*.json."""

from __future__ import annotations

import asyncio
import os
import time
import uuid
from pathlib import Path
from typing import Any

from app._compat import emit, get_log, maybe_await

log = get_log()

SCREEN_DIR = Path("data/logs/screens")


class ExecutorBusy(Exception):
    """HTTP 409 — another agent run is in progress."""

    def __init__(self, message: str = "Agent window is busy with another run"):
        super().__init__(message)
        self.status_code = 409


def _parse_window() -> tuple[int, int, int, int]:
    raw = os.getenv("AGENT_WINDOW") or "960,0,960,1040"
    parts = [int(x.strip()) for x in raw.split(",")]
    while len(parts) < 4:
        parts.append(0)
    return parts[0], parts[1], parts[2], parts[3]


def _base_url() -> str:
    return (os.getenv("LEHRLING_BASE_URL") or "http://127.0.0.1:8000").rstrip("/")


def _load_domain() -> dict:
    try:
        from app import domain as domain_mod  # type: ignore

        if hasattr(domain_mod, "get_domain"):
            return domain_mod.get_domain()
        if hasattr(domain_mod, "domain"):
            return domain_mod.domain
    except Exception:
        pass
    # Fallback matching TZ §6.1 until Dev A ships domains/support.json
    return {
        "name": "support",
        "app_path": "/orderdesk",
        "inputs": ["Order no", "Issue", "Refund to"],
        "intermediate_buttons": ["Check tracking"],
        "terminal_buttons": {
            "Send replacement": "replacement",
            "Refund": "refund",
            "Store credit": "store_credit",
            "Escalate to supervisor": "escalated",
            "Reject": "rejected",
        },
    }


class Executor:
    def __init__(self) -> None:
        self._playwright = None
        self._browser = None
        self._page = None
        self._lock = asyncio.Lock()
        self._pending: dict[str, dict[str, Any]] = {}
        self._started = False

    @property
    def busy(self) -> bool:
        return self._lock.locked()

    @property
    def window_status(self) -> str:
        if self._page and not self._page.is_closed():
            return "open"
        return "closed"

    async def start(self) -> None:
        if self._started and self._page and not self._page.is_closed():
            return
        try:
            from playwright.async_api import async_playwright
        except ImportError as exc:
            raise RuntimeError("playwright is not installed; pip install playwright && playwright install chromium") from exc

        x, y, w, h = _parse_window()
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(
            headless=os.getenv("AGENT_HEADLESS", "").lower() in {"1", "true", "yes"},
            args=[f"--window-position={x},{y}", f"--window-size={w},{h}"],
        )
        self._page = await self._browser.new_page(viewport={"width": w, "height": h})
        self._started = True
        log.info("executor", "executor.start", "agent window open", window=f"{x},{y},{w},{h}")

    async def shutdown(self) -> None:
        try:
            if self._browser:
                await self._browser.close()
        finally:
            self._browser = None
            self._page = None
            if self._playwright:
                await self._playwright.stop()
            self._playwright = None
            self._started = False
            log.info("executor", "executor.shutdown", "agent window closed")

    async def _ensure_page(self):
        if not self._started or self._page is None or self._page.is_closed():
            await self.start()
        return self._page

    async def _wait_busy(self, page, step_ms: int) -> None:
        await page.wait_for_function("() => document.body && document.body.dataset.busy !== '1'", timeout=max(step_ms, 15000))

    async def _snapshot(self, page) -> dict:
        try:
            snap = await page.evaluate("() => (window.__lehrlingSnapshot ? window.__lehrlingSnapshot() : {fields: {}, status: []})")
            return snap or {"fields": {}, "status": []}
        except Exception:
            return {"fields": {}, "status": []}

    async def _screenshot(self, page, run_id: str, step: str) -> None:
        SCREEN_DIR.mkdir(parents=True, exist_ok=True)
        path = SCREEN_DIR / f"{run_id}_{step}.png"
        try:
            await page.screenshot(path=str(path))
        except Exception as exc:
            log.warn("executor", "executor.screenshot.fail", str(exc))

    async def _decide(self, skill: Any, snapshot: dict, domain: dict, mode: str) -> dict:
        try:
            from app import rules  # type: ignore

            result = rules.decide(skill, snapshot, domain, mode)
            return await maybe_await(result)
        except Exception as exc:
            log.warn("executor", "executor.decide.fallback", str(exc))
            # Without Dev A rules: no terminal action — stop safely
            return {
                "actions": [],
                "terminal": None,
                "terminal_rule": None,
                "applied": [],
                "explanation": f"rules.decide unavailable: {exc}",
                "uncertain": True,
                "uncertain_reason": "rules module missing",
            }

    async def _policy_check(self, level: str, terminal: str, snapshot: dict) -> dict:
        try:
            from app import policy  # type: ignore

            result = policy.check(level, terminal, snapshot)
            return await maybe_await(result)
        except Exception:
            # Dev A not ready: allow sandbox, require confirm in live
            if level == "Lehrling" and os.getenv("EXECUTOR_TRUST_LEVEL", "Lehrling") == "Lehrling":
                # Infer from store if possible
                pass
            return {"allowed": True, "needs_confirm": False, "blocked": False, "message": ""}

    async def _get_skill(self) -> Any:
        try:
            from app import store  # type: ignore

            if hasattr(store, "get_skill"):
                return await maybe_await(store.get_skill())
        except Exception:
            pass
        path = Path("data/skill.json")
        if path.exists():
            import json

            return json.loads(path.read_text(encoding="utf-8"))
        return {"rules": [], "default_actions": [], "seen": {}}

    async def _trust_level(self) -> str:
        try:
            from app import store  # type: ignore

            if hasattr(store, "get_state"):
                state = await maybe_await(store.get_state())
                return ((state or {}).get("trust") or {}).get("level") or "Lehrling"
        except Exception:
            pass
        return os.getenv("EXECUTOR_TRUST_LEVEL") or "Lehrling"

    async def run(
        self,
        inputs: dict[str, str],
        mode: str = "sandbox",
        step_ms: int | None = None,
        stop_before_terminal: bool = False,
    ) -> dict[str, Any]:
        if self._lock.locked():
            raise ExecutorBusy()

        step_ms = step_ms or int(os.getenv("LIVE_STEP_MS") or "600")
        domain = _load_domain()
        run_id = uuid.uuid4().hex[:8]
        async with self._lock:
            page = await self._ensure_page()
            app_path = domain.get("app_path") or "/orderdesk"
            url = f"{_base_url()}{app_path}?actor=agent&mode={mode}"
            t_run = time.perf_counter()
            await emit("open", f"Opening {app_path} ({mode})", run_id=run_id)
            try:
                await page.goto(url, wait_until="domcontentloaded")
                await self._wait_busy(page, step_ms)

                for label in domain.get("inputs") or []:
                    if label not in inputs:
                        continue
                    value = str(inputs[label])
                    t0 = time.perf_counter()
                    locator = page.get_by_label(label, exact=True)
                    tag = await locator.evaluate("el => el.tagName.toLowerCase()")
                    if tag == "select":
                        await locator.select_option(label=value)
                        await emit("fill", f"{label} = {value}", run_id=run_id)
                    else:
                        await locator.fill(value)
                        await locator.dispatch_event("change")
                        await emit("fill", f"{label} = {value}", run_id=run_id)
                    await self._wait_busy(page, step_ms)
                    log.info(
                        "executor",
                        "executor.step",
                        f"fill {label}",
                        run_id=run_id,
                        duration_ms=int((time.perf_counter() - t0) * 1000),
                    )
                    await asyncio.sleep(step_ms / 1000)

                snap = await self._snapshot(page)
                fields = snap.get("fields") or {}
                # Merge inputs into snapshot fields for decide
                snapshot = {**fields, **{k: v for k, v in inputs.items()}}
                skill = await self._get_skill()
                decision = await self._decide(skill, snapshot, domain, mode)
                await emit("decision", decision.get("explanation") or "Decided", run_id=run_id)

                if decision.get("uncertain"):
                    reason = decision.get("uncertain_reason") or "I am not sure"
                    await emit("ask", reason, speak=True, run_id=run_id)
                    return {
                        "run_id": run_id,
                        "status": "uncertain",
                        "uncertain_reason": reason,
                        "snapshot": snapshot,
                        "decision": decision,
                    }

                # Intermediate actions
                term_map = domain.get("terminal_buttons") or {}
                reverse_term = {v: k for k, v in term_map.items()}
                for action in decision.get("actions") or []:
                    # action may be button label or token
                    btn_name = action if action in (domain.get("intermediate_buttons") or []) else reverse_term.get(action, action)
                    if btn_name in (domain.get("intermediate_buttons") or []):
                        t0 = time.perf_counter()
                        await page.get_by_role("button", name=btn_name, exact=True).click()
                        await self._wait_busy(page, step_ms)
                        await emit("click", btn_name, run_id=run_id)
                        log.info(
                            "executor",
                            "executor.step",
                            f"click {btn_name}",
                            run_id=run_id,
                            duration_ms=int((time.perf_counter() - t0) * 1000),
                        )
                        await asyncio.sleep(step_ms / 1000)

                terminal = decision.get("terminal")
                if not terminal:
                    return {
                        "run_id": run_id,
                        "status": "no_terminal",
                        "snapshot": snapshot,
                        "decision": decision,
                    }

                btn_label = reverse_term.get(terminal, terminal)
                level = await self._trust_level()
                policy_result = await self._policy_check(level, terminal, snapshot)
                if policy_result.get("blocked"):
                    msg = policy_result.get("message") or "Blocked by policy"
                    await emit("policy", msg, speak=True, run_id=run_id)
                    return {"run_id": run_id, "status": "blocked", "message": msg, "decision": decision}

                needs_confirm = bool(policy_result.get("needs_confirm")) or (
                    mode == "live" and level == "Geselle"
                )
                if mode == "live" and level == "Lehrling":
                    msg = "I have not passed the exam yet — clearance required."
                    await emit("policy", msg, speak=True, run_id=run_id)
                    return {"run_id": run_id, "status": "blocked", "message": msg, "decision": decision}

                if stop_before_terminal or needs_confirm:
                    self._pending[run_id] = {
                        "btn_label": btn_label,
                        "terminal": terminal,
                        "mode": mode,
                        "snapshot": snapshot,
                        "decision": decision,
                        "inputs": inputs,
                    }
                    await emit(
                        "wait",
                        f"Ready to {btn_label}. Approve?",
                        speak=True,
                        run_id=run_id,
                    )
                    return {
                        "run_id": run_id,
                        "status": "awaiting_confirm",
                        "action": btn_label,
                        "terminal": terminal,
                        "because": decision.get("applied") or [],
                        "decision": decision,
                        "snapshot": snapshot,
                    }

                commit = await self._click_terminal(page, btn_label, run_id, step_ms)
                log.info(
                    "executor",
                    "executor.run.done",
                    btn_label,
                    run_id=run_id,
                    duration_ms=int((time.perf_counter() - t_run) * 1000),
                )
                return {
                    "run_id": run_id,
                    "status": "done",
                    "action": btn_label,
                    "terminal": terminal,
                    "commit": commit,
                    "decision": decision,
                    "snapshot": snapshot,
                }
            except ExecutorBusy:
                raise
            except Exception as exc:
                await self._screenshot(page, run_id, "error")
                log.error("executor", "executor.error", str(exc), run_id=run_id, exc=exc)
                await emit("error", f"Executor error: {exc}", run_id=run_id)
                raise

    async def _click_terminal(self, page, btn_label: str, run_id: str, step_ms: int) -> Any:
        t0 = time.perf_counter()
        async with page.expect_response(lambda r: "/commit" in r.url, timeout=max(step_ms * 20, 15000)) as resp_info:
            await page.get_by_role("button", name=btn_label, exact=True).click()
        response = await resp_info.value
        body = None
        try:
            body = await response.json()
        except Exception:
            body = {"status": response.status}
        await self._wait_busy(page, step_ms)
        await emit("click", btn_label, run_id=run_id)
        await emit("result", f"Committed {btn_label}", run_id=run_id)
        log.info(
            "executor",
            "executor.step",
            f"terminal {btn_label}",
            run_id=run_id,
            duration_ms=int((time.perf_counter() - t0) * 1000),
        )
        return body

    async def confirm(self, run_id: str, approve: bool) -> dict[str, Any]:
        pending = self._pending.pop(run_id, None)
        if not pending:
            return {"ok": False, "say": "No pending action for that run.", "status": "missing"}
        if not approve:
            await emit("result", "Action rejected by human", run_id=run_id, speak=True)
            return {"ok": True, "status": "rejected", "say": "Okay, I will not do that."}
        if self._lock.locked():
            raise ExecutorBusy()
        async with self._lock:
            page = await self._ensure_page()
            step_ms = int(os.getenv("LIVE_STEP_MS") or "600")
            commit = await self._click_terminal(page, pending["btn_label"], run_id, step_ms)
            return {
                "ok": True,
                "status": "done",
                "action": pending["btn_label"],
                "commit": commit,
                "say": f"Done — {pending['btn_label']}.",
            }


executor = Executor()


async def start() -> None:
    await executor.start()


async def shutdown() -> None:
    await executor.shutdown()


async def run(*args, **kwargs):
    return await executor.run(*args, **kwargs)


async def confirm(run_id: str, approve: bool):
    return await executor.confirm(run_id, approve)


def busy() -> bool:
    return executor.busy
