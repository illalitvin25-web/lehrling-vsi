"""M2 — Grok text / STT / TTS (Dev B). Real xAI calls only; disk cache of real responses."""

from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any

import httpx
from openai import AsyncOpenAI

from app._compat import emit, get_log

log = get_log()

CACHE_DIR = Path("data/grok_cache")
GROK_LOG_DIR = Path("data/logs/grok")
XAI_BASE = "https://api.x.ai/v1"


class GrokUnavailable(Exception):
    """Raised when XAI_API_KEY is missing or the API cannot be reached."""


def _api_key() -> str:
    key = (os.getenv("XAI_API_KEY") or "").strip()
    if not key:
        raise GrokUnavailable(
            "XAI_API_KEY is not set. Put it in .env (never commit). Grok calls cannot be mocked."
        )
    return key


def _client() -> AsyncOpenAI:
    return AsyncOpenAI(api_key=_api_key(), base_url=XAI_BASE)


def _model(fast: bool = False) -> str:
    if fast:
        return os.getenv("GROK_MODEL_FAST") or os.getenv("GROK_MODEL") or "grok-2-latest"
    return os.getenv("GROK_MODEL") or "grok-2-latest"


def _cache_path(kind: str, system: str, payload: Any, fast: bool) -> Path:
    raw = json.dumps({"kind": kind, "system": system, "payload": payload, "fast": fast}, sort_keys=True)
    digest = hashlib.sha256(raw.encode()).hexdigest()
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    return CACHE_DIR / f"{kind}_{digest}.json"


def _extract_json(text: str) -> dict:
    text = (text or "").strip()
    if not text:
        raise ValueError("empty model response")
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start >= 0 and end > start:
            return json.loads(text[start : end + 1])
        raise


def _write_grok_dump(seq_hint: str, kind: str, request: dict, response: Any) -> None:
    GROK_LOG_DIR.mkdir(parents=True, exist_ok=True)
    path = GROK_LOG_DIR / f"{seq_hint}_{kind}.json"
    try:
        path.write_text(
            json.dumps({"request": request, "response": response}, ensure_ascii=False, indent=2)[:200_000],
            encoding="utf-8",
        )
    except Exception as exc:
        log.warn("grok", "grok.dump.error", str(exc))


async def chat_json(kind: str, system: str, payload: Any, fast: bool = False) -> dict:
    """Call Grok in JSON mode. Caches only real API answers under data/grok_cache/."""
    cache_file = _cache_path(kind, system, payload, fast)
    if cache_file.exists():
        data = json.loads(cache_file.read_text(encoding="utf-8"))
        log.info(
            "grok",
            "grok.call.done",
            f"{kind} cache hit",
            kind=kind,
            model=data.get("model"),
            cache_hit=True,
            duration_ms=0,
            tokens_in=data.get("tokens_in"),
            tokens_out=data.get("tokens_out"),
        )
        return data["result"]

    await emit("read", "Thinking with Grok…")
    model = _model(fast)
    user_content = payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False)
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": user_content},
    ]
    req_dump = {"model": model, "messages": messages, "kind": kind}
    t0 = time.perf_counter()
    log.info("grok", "grok.call.start", kind, kind=kind, model=model, cache_hit=False)

    client = _client()
    use_json_format = True
    last_error: Exception | None = None
    result: dict | None = None
    usage: dict[str, Any] = {}

    for attempt in range(2):
        try:
            kwargs: dict[str, Any] = {
                "model": model,
                "messages": messages,
                "temperature": 0,
            }
            if use_json_format:
                kwargs["response_format"] = {"type": "json_object"}
            try:
                completion = await client.chat.completions.create(**kwargs)
            except Exception as api_err:
                err_text = str(api_err).lower()
                if use_json_format and ("response_format" in err_text or "json_object" in err_text):
                    use_json_format = False
                    log.warn("grok", "grok.call.retry", "response_format rejected; extracting JSON", kind=kind)
                    completion = await client.chat.completions.create(
                        model=model, messages=messages, temperature=0
                    )
                else:
                    raise

            text = (completion.choices[0].message.content or "") if completion.choices else ""
            if completion.usage:
                usage = {
                    "tokens_in": getattr(completion.usage, "prompt_tokens", None),
                    "tokens_out": getattr(completion.usage, "completion_tokens", None),
                }
            result = _extract_json(text)
            _write_grok_dump(str(int(time.time())), kind, req_dump, {"text": text, "parsed": result})
            break
        except GrokUnavailable:
            raise
        except Exception as exc:
            last_error = exc
            log.warn(
                "grok",
                "grok.call.retry",
                f"attempt {attempt + 1} failed: {exc}",
                kind=kind,
                reason=str(exc)[:500],
            )
            if attempt == 0:
                messages = messages + [
                    {
                        "role": "user",
                        "content": "Your previous reply was not valid JSON. Return ONLY a JSON object.",
                    }
                ]
                continue
            log.error("grok", "grok.call.error", str(exc), kind=kind, exc=exc)
            raise GrokUnavailable(f"Grok chat_json({kind}) failed: {exc}") from exc

    if result is None:
        raise GrokUnavailable(f"Grok chat_json({kind}) failed: {last_error}")

    duration_ms = int((time.perf_counter() - t0) * 1000)
    cache_file.write_text(
        json.dumps({"result": result, "model": model, **usage}, ensure_ascii=False),
        encoding="utf-8",
    )
    log.info(
        "grok",
        "grok.call.done",
        f"{kind} ok",
        kind=kind,
        model=model,
        cache_hit=False,
        duration_ms=duration_ms,
        **usage,
    )
    return result


async def transcribe(wav_bytes: bytes) -> str:
    """STT via POST https://api.x.ai/v1/stt (multipart; model/language before file)."""
    if not wav_bytes:
        raise GrokUnavailable("transcribe: empty WAV")
    t0 = time.perf_counter()
    log.info("stt", "stt.start", "transcribe", size=len(wav_bytes))
    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            files = {
                "model": (None, "grok-voice-transcribe-2.0"),
                "language": (None, "en"),
                "file": ("audio.wav", wav_bytes, "audio/wav"),
            }
            resp = await client.post(
                f"{XAI_BASE}/stt",
                headers={"Authorization": f"Bearer {_api_key()}"},
                files=files,
            )
            resp.raise_for_status()
            data = resp.json()
            text = data.get("text") or data.get("transcript") or data.get("result") or ""
            if isinstance(text, dict):
                text = text.get("text", "")
            text = str(text).strip()
    except GrokUnavailable:
        raise
    except Exception as exc:
        log.error("stt", "stt.error", str(exc), exc=exc, size=len(wav_bytes))
        raise GrokUnavailable(f"STT failed: {exc}") from exc

    duration_ms = int((time.perf_counter() - t0) * 1000)
    log.info(
        "stt",
        "stt.done",
        text[:200],
        size=len(wav_bytes),
        duration_ms=duration_ms,
        text=text[:500],
    )
    return text


async def tts(text: str) -> bytes:
    """TTS via POST https://api.x.ai/v1/tts → mp3 bytes."""
    text = (text or "").strip()
    if not text:
        raise GrokUnavailable("tts: empty text")
    voice_id = os.getenv("VOICE_ID") or "eve"
    language = os.getenv("VOICE_LANGUAGE") or "en"
    t0 = time.perf_counter()
    log.info("tts", "tts.start", text[:80], chars=len(text))
    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            resp = await client.post(
                f"{XAI_BASE}/tts",
                headers={
                    "Authorization": f"Bearer {_api_key()}",
                    "Content-Type": "application/json",
                },
                json={"text": text, "voice_id": voice_id, "language": language},
            )
            resp.raise_for_status()
            ctype = resp.headers.get("content-type", "")
            if "application/json" in ctype:
                data = resp.json()
                # Some gateways return base64 audio
                import base64

                b64 = data.get("audio") or data.get("data") or ""
                audio = base64.b64decode(b64) if b64 else b""
            else:
                audio = resp.content
            if not audio:
                raise GrokUnavailable("tts: empty audio body")
    except GrokUnavailable:
        raise
    except Exception as exc:
        log.error("tts", "tts.error", str(exc), exc=exc)
        raise GrokUnavailable(f"TTS failed: {exc}") from exc

    duration_ms = int((time.perf_counter() - t0) * 1000)
    log.info("tts", "tts.done", f"{len(audio)} bytes", size=len(audio), duration_ms=duration_ms, chars=len(text))
    return audio


async def health_text() -> str:
    try:
        result = await chat_json("ping", 'Return {"ok":true}', {})
        return "ok" if result.get("ok") is True else f"error: unexpected {result!r}"
    except Exception as exc:
        return f"error: {exc}"


async def health_stt() -> str:
    # Minimal silent-ish WAV header + tiny payload — API may reject; status still useful.
    try:
        # 0.1s mono 16-bit PCM silence WAV
        import struct
        import io

        rate = 16000
        n = rate // 10
        buf = io.BytesIO()
        data_size = n * 2
        buf.write(b"RIFF")
        buf.write(struct.pack("<I", 36 + data_size))
        buf.write(b"WAVEfmt ")
        buf.write(struct.pack("<IHHIIHH", 16, 1, 1, rate, rate * 2, 2, 16))
        buf.write(b"data")
        buf.write(struct.pack("<I", data_size))
        buf.write(b"\x00" * data_size)
        await transcribe(buf.getvalue())
        return "ok"
    except Exception as exc:
        return f"error: {exc}"


async def health_tts() -> str:
    try:
        audio = await tts("Hello")
        return "ok" if audio else "error: empty"
    except Exception as exc:
        return f"error: {exc}"


async def list_models() -> list[str]:
    """Helper for phase 0 key check — prints model ids for GROK_MODEL selection."""
    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.get(
            f"{XAI_BASE}/models",
            headers={"Authorization": f"Bearer {_api_key()}"},
        )
        resp.raise_for_status()
        data = resp.json()
        items = data.get("data") or data.get("models") or []
        return [m.get("id") or m.get("name") or str(m) for m in items]
