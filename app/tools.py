"""M10 — agent actions shared by voice, coach buttons, and e2e (Dev B)."""

from __future__ import annotations

import os
from typing import Any, Awaitable, Callable

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel

from app import voice_intents
from app._compat import get_log, maybe_await
from app.grok import GrokUnavailable, transcribe, tts

log = get_log()

router = APIRouter()

ToolFn = Callable[..., Awaitable[dict]]


async def _store_call(attr: str, *args, default=None, **kwargs):
    try:
        from app import store  # type: ignore

        fn = getattr(store, attr, None)
        if fn is None:
            return default
        return await maybe_await(fn(*args, **kwargs))
    except Exception:
        return default


async def _module_call(module: str, attr: str, *args, **kwargs):
    import importlib

    mod = importlib.import_module(f"app.{module}")
    fn = getattr(mod, attr)
    return await maybe_await(fn(*args, **kwargs))


async def _get_mode() -> str:
    mode = await _store_call("get_mode", default=None)
    if mode:
        return mode if isinstance(mode, str) else str(mode)
    state = await _store_call("get_state", default={}) or {}
    return ((state.get("conversation") or {}).get("mode")) or "idle"


async def _set_mode(mode: str, **ctx: Any) -> None:
    await _store_call("set_mode", mode, **ctx)


def _missing(dev_a: str) -> dict:
    return {
        "say": f"Waiting on Dev A for {dev_a}.",
        "error": "missing_dev_a",
        "dependency": dev_a,
    }


# —— 14 tools (TZ §6.7) ————————————————————————————————————————————————


async def get_state(**_args: Any) -> dict:
    state = await _store_call("get_state", default=None)
    if state is None:
        return {
            "say": "Core state is not available yet — Dev A store is missing.",
            "state": {},
            "error": "missing_dev_a",
        }
    mode = ((state.get("conversation") or {}).get("mode")) or "idle"
    question = (state.get("conversation") or {}).get("question")
    pending = state.get("pending")
    bits = [f"Mode {mode}."]
    if question:
        bits.append(f"I am asking: {question}")
    if pending:
        bits.append(f"Waiting for approval on {pending.get('action') or pending.get('order_no')}.")
    level = ((state.get("trust") or {}).get("level")) or "Lehrling"
    bits.append(f"Clearance: {level}.")
    return {"say": " ".join(bits), "state": state}


async def start_lesson(**_args: Any) -> dict:
    try:
        await _module_call("learner", "start_lesson")
    except Exception:
        await _set_mode("lesson")
        try:
            from app import events  # type: ignore

            await maybe_await(events.emit("open", "Lesson started", speak=False))
        except Exception:
            pass
    await _set_mode("lesson")
    log.info("tools", "tools.call", "start_lesson", name="start_lesson", mode="lesson")
    return {"say": "I am watching. Hold space and explain why as you work."}


async def add_comment(text: str = "", **_args: Any) -> dict:
    text = (text or _args.get("text") or "").strip()
    if not text:
        return {"say": "I need a comment text."}
    try:
        await _module_call("learner", "add_comment", text)
    except Exception:
        try:
            import httpx

            async with httpx.AsyncClient(timeout=30.0) as client:
                base = (os.getenv("LEHRLING_BASE_URL") or "http://127.0.0.1:8000").rstrip("/")
                await client.post(
                    f"{base}/api/lesson/event",
                    json={"t": 0, "op": "say", "text": text},
                )
        except Exception:
            return _missing("lesson event API")
    return {"say": "Noted."}


async def stop_and_learn(**_args: Any) -> dict:
    try:
        result = await _module_call("learner", "learn")
    except Exception as exc:
        return {**_missing("learner.learn"), "detail": str(exc)}
    questions = (result or {}).get("questions") or []
    if questions:
        await _set_mode("answering", question=questions[0] if isinstance(questions[0], str) else questions[0].get("text"))
        q = questions[0] if isinstance(questions[0], str) else questions[0].get("text", "")
        rules_n = len((result or {}).get("rules") or [])
        return {"say": f"I learned {rules_n} rules. My question: {q}", "result": result}
    await _set_mode("idle")
    rules_n = len((result or {}).get("rules") or [])
    return {"say": f"I learned {rules_n} rules.", "result": result}


async def answer_question(text: str = "", **_args: Any) -> dict:
    text = (text or _args.get("text") or "").strip()
    if not text:
        return {"say": "Please answer the question."}
    try:
        result = await _module_call("learner", "answer", text)
    except Exception as exc:
        return {**_missing("learner.answer"), "detail": str(exc)}
    questions = (result or {}).get("questions") or []
    if questions:
        q = questions[0] if isinstance(questions[0], str) else questions[0].get("text", "")
        await _set_mode("answering", question=q)
        return {"say": f"Updated. Next question: {q}", "result": result}
    await _set_mode("idle")
    return {"say": "Thanks — rules updated.", "result": result}


async def start_exam(**_args: Any) -> dict:
    try:
        from app import exam  # type: ignore
        import asyncio

        asyncio.create_task(maybe_await(exam.run()))
        return {"say": "Starting the exam in the sandbox. I will announce the result."}
    except Exception as exc:
        return {**_missing("exam.run"), "detail": str(exc)}


async def exam_result(**_args: Any) -> dict:
    try:
        result = await _module_call("exam", "last_result")
    except Exception:
        state = await _store_call("get_state", default={}) or {}
        result = state.get("exam")
    if not result:
        return {"say": "No exam result yet."}
    passed = result.get("passed")
    total = result.get("total")
    failed = result.get("failed") or []
    if failed:
        return {"say": f"{passed} out of {total}. I failed {', '.join(failed)}.", "result": result}
    return {"say": f"All {total} cases passed.", "result": result}


async def explain(case: str | None = None, **_args: Any) -> dict:
    case = case or _args.get("case")
    try:
        result = await _module_call("exam", "explain", case)
        say = (result or {}).get("say") or (result or {}).get("explanation") or str(result)
        return {"say": say, "result": result}
    except Exception:
        state = await _store_call("get_state", default={}) or {}
        pending = state.get("pending") or {}
        if pending:
            because = pending.get("because") or []
            return {"say": f"I chose {pending.get('action')} because of {', '.join(map(str, because)) or 'the learned rules'}."}
        return {"say": "I do not have an explanation yet."}


async def teach(text: str = "", case: str | None = None, **_args: Any) -> dict:
    text = (text or _args.get("text") or "").strip()
    case = case or _args.get("case")
    if not text:
        return {"say": "Please explain what I should learn."}
    try:
        result = await _module_call("learner", "teach", text, case=case)
    except Exception as exc:
        return {**_missing("learner.teach"), "detail": str(exc)}
    await _set_mode("idle")
    return {"say": "I added a new rule from your feedback.", "result": result}


async def add_rule(text: str = "", **_args: Any) -> dict:
    text = (text or _args.get("text") or "").strip()
    if not text:
        return {"say": "What rule should I add?"}
    try:
        result = await _module_call("learner", "add_rule", text)
    except Exception as exc:
        try:
            result = await _module_call("impact", "add_rule", text)
        except Exception as exc2:
            return {**_missing("learner.add_rule / impact"), "detail": f"{exc}; {exc2}"}
    if isinstance(result, dict) and result.get("question"):
        await _set_mode("confirming_rule", question=result["question"])
        return {"say": result["question"], "result": result}
    changes = (result or {}).get("changes") if isinstance(result, dict) else None
    n = len(changes or [])
    await _set_mode("confirming_rule")
    if n:
        return {
            "say": f"Your rule changes {n} exam decision(s). Should I adopt it?",
            "result": result,
        }
    return {"say": "I drafted the rule. Should I adopt it?", "result": result}


async def confirm_rule(approve: bool = False, **_args: Any) -> dict:
    if "approve" in _args:
        approve = bool(_args["approve"])
    try:
        result = await _module_call("learner", "confirm_rule", approve)
    except Exception:
        try:
            result = await _module_call("impact", "confirm_rule", approve)
        except Exception as exc:
            return {**_missing("confirm_rule"), "detail": str(exc)}
    await _set_mode("idle")
    if approve:
        return {"say": "Rule adopted. I will re-check the affected cases.", "result": result}
    return {"say": "Okay, I discarded that rule.", "result": result}


async def run_ticket(order_no: str = "", issue: str = "", refund_to: str = "", **_args: Any) -> dict:
    order_no = str(order_no or _args.get("order_no") or "")
    issue = str(issue or _args.get("issue") or "")
    refund_to = str(refund_to or _args.get("refund_to") or "Original payment")
    if not order_no or not issue:
        return {"say": "I need order_no and issue."}

    # Wait for exam if Dev A exposes exam.done
    try:
        from app import exam  # type: ignore
        import asyncio

        done = getattr(exam, "done", None)
        if done is not None:
            await emit_wait_exam(done)
    except Exception:
        pass

    level = "Lehrling"
    state = await _store_call("get_state", default={}) or {}
    level = ((state.get("trust") or {}).get("level")) or level

    from app.executor import ExecutorBusy, executor

    inputs = {"Order no": order_no, "Issue": issue, "Refund to": refund_to}
    try:
        result = await executor.run(inputs, mode="live", stop_before_terminal=(level == "Geselle"))
    except ExecutorBusy as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except Exception as exc:
        return {"say": f"I could not run the ticket: {exc}", "error": str(exc)}

    status = result.get("status")
    if status == "blocked":
        await _set_mode("idle")
        return {"say": result.get("message") or "I am not cleared for live work yet.", "result": result}
    if status == "uncertain":
        await _set_mode("teaching", case=order_no)
        return {"say": result.get("uncertain_reason") or "I do not know — please teach me.", "result": result}
    if status == "awaiting_confirm":
        await _set_mode("deciding")
        await _store_call(
            "set_pending",
            {
                "run_id": result.get("run_id"),
                "order_no": order_no,
                "action": result.get("action"),
                "because": result.get("because") or [],
            },
        )
        return {
            "say": f"I would {result.get('action')}. Approve?",
            "result": result,
            "run_id": result.get("run_id"),
        }
    await _set_mode("idle")
    return {"say": f"Done: {result.get('action') or status}.", "result": result}


async def emit_wait_exam(done_obj: Any) -> None:
    import asyncio

    from app._compat import emit

    await emit("wait", "Finishing the exam first.", speak=True)
    if asyncio.iscoroutine(done_obj) or asyncio.isfuture(done_obj):
        await asyncio.wait_for(done_obj, timeout=30)
    elif hasattr(done_obj, "wait"):
        await asyncio.wait_for(done_obj.wait(), timeout=30)


async def decide(approve: bool = False, **_args: Any) -> dict:
    if "approve" in _args:
        approve = bool(_args["approve"])
    state = await _store_call("get_state", default={}) or {}
    pending = state.get("pending") or {}
    run_id = pending.get("run_id")
    from app.executor import executor

    if not run_id:
        # Fall back to executor-local pending (store may not be wired yet)
        if executor._pending:
            run_id = next(iter(executor._pending.keys()))
        else:
            return {"say": "Nothing is waiting for approval."}

    result = await executor.confirm(run_id, approve)
    await _set_mode("idle")
    await _store_call("set_pending", None)
    try:
        from app import trust  # type: ignore

        await maybe_await(trust.on_confirm(approve) if approve else trust.on_reject())
    except Exception:
        pass
    return {"say": result.get("say") or ("Approved." if approve else "Rejected."), "result": result}


async def undo_last(**_args: Any) -> dict:
    try:
        result = await _module_call("store", "undo_last")
    except Exception:
        try:
            import httpx

            base = (os.getenv("LEHRLING_BASE_URL") or "http://127.0.0.1:8000").rstrip("/")
            async with httpx.AsyncClient(timeout=30.0) as client:
                # Discover last log id
                resp = await client.get(f"{base}/api/log")
                if resp.status_code >= 400:
                    return _missing("undo log API")
                rows = resp.json()
                if isinstance(rows, dict):
                    rows = rows.get("items") or rows.get("log") or []
                if not rows:
                    return {"say": "Nothing to undo."}
                last = rows[0] if isinstance(rows[0], dict) else {"id": rows[0]}
                lid = last.get("id")
                und = await client.post(f"{base}/api/log/{lid}/undo")
                und.raise_for_status()
                result = und.json()
        except Exception as exc:
            return {**_missing("undo"), "detail": str(exc)}
    try:
        from app import trust  # type: ignore

        await maybe_await(trust.on_reject())
    except Exception:
        pass
    return {"say": "Undone.", "result": result}


TOOL_FUNCTIONS: dict[str, ToolFn] = {
    "get_state": get_state,
    "start_lesson": start_lesson,
    "add_comment": add_comment,
    "stop_and_learn": stop_and_learn,
    "answer_question": answer_question,
    "start_exam": start_exam,
    "exam_result": exam_result,
    "explain": explain,
    "teach": teach,
    "add_rule": add_rule,
    "confirm_rule": confirm_rule,
    "run_ticket": run_ticket,
    "decide": decide,
    "undo_last": undo_last,
}

TOOL_SCHEMAS: list[dict[str, Any]] = [
    {
        "type": "function",
        "name": "get_state",
        "description": "Get current Lehrling state and what we wait from the human.",
        "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "type": "function",
        "name": "start_lesson",
        "description": "Start a lesson so the master can demonstrate tickets.",
        "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "type": "function",
        "name": "add_comment",
        "description": "Add a spoken or typed phrase into the lesson trace.",
        "parameters": {
            "type": "object",
            "properties": {"text": {"type": "string"}},
            "required": ["text"],
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "stop_and_learn",
        "description": "Stop the lesson and infer rules with Grok.",
        "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "type": "function",
        "name": "answer_question",
        "description": "Answer Lehrling's clarifying question after learning.",
        "parameters": {
            "type": "object",
            "properties": {"text": {"type": "string"}},
            "required": ["text"],
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "start_exam",
        "description": "Start the sandbox exam in the background.",
        "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "type": "function",
        "name": "exam_result",
        "description": "Report the last exam score.",
        "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "type": "function",
        "name": "explain",
        "description": "Explain why a case or pending action was chosen.",
        "parameters": {
            "type": "object",
            "properties": {"case": {"type": "string"}},
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "teach",
        "description": "Learn from human feedback after a failure or uncertainty.",
        "parameters": {
            "type": "object",
            "properties": {"text": {"type": "string"}, "case": {"type": "string"}},
            "required": ["text"],
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "add_rule",
        "description": "Propose a new company rule from the judge or master.",
        "parameters": {
            "type": "object",
            "properties": {"text": {"type": "string"}},
            "required": ["text"],
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "confirm_rule",
        "description": "Accept or reject the proposed rule.",
        "parameters": {
            "type": "object",
            "properties": {"approve": {"type": "boolean"}},
            "required": ["approve"],
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "run_ticket",
        "description": "Handle a live support ticket in OrderDesk.",
        "parameters": {
            "type": "object",
            "properties": {
                "order_no": {"type": "string"},
                "issue": {"type": "string"},
                "refund_to": {"type": "string"},
            },
            "required": ["order_no", "issue"],
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "decide",
        "description": "Approve or reject the pending live action.",
        "parameters": {
            "type": "object",
            "properties": {"approve": {"type": "boolean"}},
            "required": ["approve"],
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "undo_last",
        "description": "Undo the last agent action in the journal.",
        "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
    },
]


async def call_tool(name: str, arguments: dict | None = None) -> dict:
    fn = TOOL_FUNCTIONS.get(name)
    if not fn:
        return {"say": f"Unknown tool {name}.", "error": "unknown_tool"}
    args = arguments or {}
    before = await _get_mode()
    try:
        result = await fn(**args)
    except HTTPException:
        raise
    except Exception as exc:
        log.error("tools", "tools.error", str(exc), name=name, exc=exc)
        return {"say": f"Tool {name} failed.", "error": str(exc)}
    after = await _get_mode()
    say = (result or {}).get("say", "")
    log.info(
        "tools",
        "tools.call",
        name,
        name=name,
        args={k: v for k, v in args.items()},
        say=say,
        mode_before=before,
        mode_after=after,
    )
    return result or {"say": ""}


@router.post("/api/tools/{name}")
async def http_tool(name: str, body: dict | None = None):
    if name not in TOOL_FUNCTIONS:
        raise HTTPException(status_code=404, detail=f"unknown tool {name}")
    return await call_tool(name, body or {})


@router.post("/api/voice/transcribe")
async def voice_transcribe(file: UploadFile = File(...)):
    wav = await file.read()
    try:
        text = await transcribe(wav)
    except GrokUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    # Lesson say event — Dev A lesson API
    try:
        import httpx

        base = (os.getenv("LEHRLING_BASE_URL") or "http://127.0.0.1:8000").rstrip("/")
        async with httpx.AsyncClient(timeout=30.0) as client:
            await client.post(f"{base}/api/lesson/event", json={"t": 0, "op": "say", "text": text})
    except Exception as exc:
        log.warn("stt", "lesson.event.fail", str(exc))
    return {"text": text, "say": text}


class TtsBody(BaseModel):
    text: str


@router.post("/api/voice/tts")
async def voice_tts(body: TtsBody):
    try:
        audio = await tts(body.text)
    except GrokUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return Response(content=audio, media_type="audio/mpeg")


class FallbackBody(BaseModel):
    text: str


@router.post("/api/voice/fallback")
async def voice_fallback(body: FallbackBody):
    mode = await _get_mode()
    plan = voice_intents.handle(body.text, mode)
    if not plan.get("name"):
        return {"say": plan.get("say") or "I did not understand.", "tool": None}
    result = await call_tool(plan["name"], plan.get("args") or {})
    return {"tool": plan["name"], "args": plan.get("args"), **result}
