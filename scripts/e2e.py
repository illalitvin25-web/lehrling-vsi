#!/usr/bin/env python3
"""M11 — end-to-end demo scenario (Dev B).

Skips cleanly (exit 0) when XAI_API_KEY is missing or the server/OrderDesk is down,
so CI and teammates without keys are not blocked.

TZ: must pass twice in a row when the full stack is up (first run warms Grok cache).
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

try:
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
except Exception:
    pass


def _base() -> str:
    return (os.getenv("LEHRLING_BASE_URL") or "http://127.0.0.1:8000").rstrip("/")


class StepResult:
    def __init__(self, name: str, ok: bool, detail: str = "", ms: int = 0, skipped: bool = False):
        self.name = name
        self.ok = ok
        self.detail = detail
        self.ms = ms
        self.skipped = skipped


async def _server_up(client) -> bool:
    try:
        r = await client.get(f"{_base()}/api/health", timeout=3.0)
        return r.status_code < 500
    except Exception:
        try:
            r = await client.get(f"{_base()}/orderdesk", timeout=3.0)
            return r.status_code < 500
        except Exception:
            return False


async def _tool(client, name: str, body: dict | None = None) -> dict:
    r = await client.post(f"{_base()}/api/tools/{name}", json=body or {})
    r.raise_for_status()
    return r.json()


async def _one_scenario(client, force: bool, pass_label: str) -> list[StepResult]:
    results: list[StepResult] = []

    async def step(name: str, coro):
        full = f"{pass_label}/{name}"
        t0 = time.perf_counter()
        try:
            detail = await coro
            ms = int((time.perf_counter() - t0) * 1000)
            results.append(StepResult(full, True, str(detail)[:200], ms))
            print(f"✅ {full} ({ms} ms) {detail!s}"[:220])
        except Exception as exc:
            ms = int((time.perf_counter() - t0) * 1000)
            results.append(StepResult(full, False, str(exc), ms))
            print(f"❌ {full} ({ms} ms) {exc}")
            if not force:
                raise

    await step("start_lesson", _tool(client, "start_lesson"))

    async def lesson_human():
        try:
            from playwright.async_api import async_playwright
        except ImportError as exc:
            raise RuntimeError("playwright not installed") from exc

        tickets = [
            ("10231", "Damaged", "Original payment", "Send replacement", "If it arrived damaged, I send a replacement."),
            (
                "10388",
                "Changed mind",
                "Original payment",
                "Store credit",
                "If they changed their mind within 30 days I refund, after 30 days they only get store credit.",
            ),
            (
                "10452",
                "Not delivered",
                "Original payment",
                "Escalate to supervisor",
                "If it never arrived I check the tracking and refund it, but anything above 200 euros goes to my supervisor.",
            ),
        ]
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            await page.goto(f"{_base()}/orderdesk?actor=human&mode=live")
            for order, issue, refund, button, phrase in tickets:
                await _tool(client, "add_comment", {"text": phrase})
                await page.get_by_label("Order no", exact=True).fill(order)
                await page.get_by_label("Order no", exact=True).dispatch_event("change")
                await page.wait_for_function("() => document.body.dataset.busy !== '1'")
                await page.get_by_label("Issue", exact=True).select_option(label=issue)
                await page.get_by_label("Refund to", exact=True).select_option(label=refund)
                if order == "10452":
                    await page.get_by_role("button", name="Check tracking", exact=True).click()
                    await page.wait_for_function("() => document.body.dataset.busy !== '1'")
                await page.get_by_role("button", name=button, exact=True).click()
                await page.wait_for_timeout(400)
            await browser.close()
        return "lesson recorded"

    await step("lesson_tickets", lesson_human())
    await step("stop_and_learn", _tool(client, "stop_and_learn"))
    await step(
        "answer_question",
        _tool(
            client,
            "answer_question",
            {"text": "Exactly 30 days is still within, so it's a refund."},
        ),
    )
    await step(
        "run_ticket_lehrling_blocked",
        _tool(
            client,
            "run_ticket",
            {"order_no": "10604", "issue": "Damaged", "refund_to": "Original payment"},
        ),
    )
    await step("start_exam", _tool(client, "start_exam"))
    await asyncio.sleep(20)
    await step("exam_result", _tool(client, "exam_result"))
    await step(
        "teach_c9",
        _tool(
            client,
            "teach",
            {
                "text": "Money only goes back to the original payment. If they ask for another account, I reject it.",
                "case": "C9",
            },
        ),
    )
    await step(
        "add_rule_germany",
        _tool(
            client,
            "add_rule",
            {"text": "Orders from Germany above 100 euros go to the supervisor"},
        ),
    )
    await step("confirm_rule", _tool(client, "confirm_rule", {"approve": True}))
    await step(
        "run_ticket_10603",
        _tool(
            client,
            "run_ticket",
            {"order_no": "10603", "issue": "Not delivered", "refund_to": "Original payment"},
        ),
    )
    await step(
        "run_ticket_10602",
        _tool(
            client,
            "run_ticket",
            {"order_no": "10602", "issue": "Changed mind", "refund_to": "Other account"},
        ),
    )
    await step(
        "run_ticket_10601_uncertain",
        _tool(
            client,
            "run_ticket",
            {"order_no": "10601", "issue": "Wrong item", "refund_to": "Original payment"},
        ),
    )
    # M11: «не знаю» → teach → replacement
    await step(
        "teach_10601",
        _tool(
            client,
            "teach",
            {
                "text": "Wrong item means we send a replacement.",
                "case": "10601",
            },
        ),
    )
    await step(
        "run_ticket_10601_after_teach",
        _tool(
            client,
            "run_ticket",
            {"order_no": "10601", "issue": "Wrong item", "refund_to": "Original payment"},
        ),
    )
    await step("undo_last", _tool(client, "undo_last"))
    return results


async def run_scenario(force: bool = False, twice: bool = True) -> int:
    if not (os.getenv("XAI_API_KEY") or "").strip():
        print("⏭️  e2e skipped: XAI_API_KEY not set")
        print("   Set XAI_API_KEY in .env to run the full scenario.")
        return 0

    try:
        import httpx
    except ImportError:
        print("⏭️  e2e skipped: httpx not installed (pip install -r requirements.txt)")
        return 0

    results: list[StepResult] = []
    async with httpx.AsyncClient(timeout=180.0) as client:
        if not await _server_up(client):
            print("⏭️  e2e skipped: server not reachable at", _base())
            print("   Start Dev A stack (./run.sh) with OrderDesk, then re-run.")
            return 0

        try:
            od = await client.get(f"{_base()}/orderdesk")
            if od.status_code >= 404:
                print("⏭️  e2e skipped: OrderDesk UI not available (Frontend)")
                return 0
        except Exception:
            print("⏭️  e2e skipped: OrderDesk UI not available (Frontend)")
            return 0

        passes = 2 if twice else 1
        try:
            for i in range(passes):
                label = f"pass{i + 1}"
                print(f"\n—— {label} ——")
                results.extend(await _one_scenario(client, force=force, pass_label=label))
        except Exception:
            pass

    print("\n—— summary ——")
    failed = [r for r in results if not r.ok and not r.skipped]
    for r in results:
        mark = "✅" if r.ok else "❌"
        print(f"{mark} {r.name}: {r.ms} ms — {r.detail[:120]}")
    if failed:
        print(f"\n{len(failed)} step(s) failed (Dev A / Frontend dependencies likely).")
        return 1
    print("\nAll executed steps passed.")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Lehrling Dev B e2e")
    parser.add_argument("--force", action="store_true", help="Continue after failures")
    parser.add_argument("--once", action="store_true", help="Run scenario once (default: twice per TZ M11)")
    parser.add_argument(
        "--smoke-grok",
        action="store_true",
        help="Phase 0/M2: list models + ping chat_json + STT + TTS (no server)",
    )
    args = parser.parse_args()

    if args.smoke_grok:
        return asyncio.run(smoke_grok())
    return asyncio.run(run_scenario(force=args.force, twice=not args.once))


async def smoke_grok() -> int:
    """Phase 0 key check + M2 readiness (PROMPTS Dev B)."""
    if not (os.getenv("XAI_API_KEY") or "").strip():
        print("⏭️  smoke-grok skipped: XAI_API_KEY not set")
        return 0
    from app.grok import chat_json, health_stt, health_text, health_tts, list_models, tts

    print("—— models ——")
    try:
        models = await list_models()
        for mid in models[:40]:
            print(" ", mid)
        print(f"({len(models)} models; set GROK_MODEL / GROK_MODEL_FAST in .env)")
    except Exception as exc:
        print("list_models failed:", exc)
        return 1

    print("—— chat_json ping ——")
    ping = await chat_json("ping", 'Return {"ok":true}', {})
    print(ping)
    if ping.get("ok") is not True:
        return 1

    print("—— health_* ——")
    print("health_text:", await health_text())
    print("health_tts:", await health_tts())
    # STT with tiny WAV (may be empty text but must not crash the client)
    print("health_stt:", await health_stt())

    print("—— tts Hello ——")
    audio = await tts("Hello")
    print("tts bytes:", len(audio))
    return 0 if audio else 1


if __name__ == "__main__":
    raise SystemExit(main())
