"""M9 / M9a — WebSocket voice relay browser ↔ Grok/Mazed (Dev B). Keys stay on server."""

from __future__ import annotations

import asyncio
import base64
import json
import os
from typing import Any, Callable, Optional

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app._compat import get_log, maybe_await
from app.tools import TOOL_SCHEMAS, call_tool

log = get_log()
router = APIRouter()

VOICE_INSTRUCTIONS = (
    "You are Lehrling, an AI apprentice in a customer support team. "
    "You never invent facts about rules, exams, tickets or decisions: you call a tool and say its `say` field, "
    "shortened if needed. Keep every answer under two sentences. "
    "Messages starting with EVENT: are notifications — say them in one short sentence. "
    "Before calling stop_and_learn, teach or add_rule, say \"Give me a moment.\" "
    "When the human answers your question, call answer_question. "
    "When they explain a mistake or answer your \"I don't know\" question, call teach. "
    "When they propose a new company rule, call add_rule; when they confirm or reject it, call confirm_rule. "
    "When they say approve or reject, call decide."
)

OnMessage = Callable[[str, dict], Any]


class VoiceProvider:
    async def start(self, instructions: str, tools: list[dict]) -> None: ...
    async def append_audio(self, b64: str) -> None: ...
    async def commit(self) -> None: ...
    async def send_event_text(self, text: str) -> None: ...
    async def close(self) -> None: ...


class GrokVoice(VoiceProvider):
    """xAI Realtime voice agent (VOICE_PROVIDER=grok)."""

    def __init__(self, on_message: OnMessage):
        self.on_message = on_message
        self._ws = None
        self._reader: asyncio.Task | None = None
        self._closed = False
        self._pending_fn_args: dict[str, str] = {}
        self._pending_fn_names: dict[str, str] = {}
        self._turn_fn_calls = 0
        self._turn_fn_done = 0
        self._turn_response_done = False
        self._turn_needs_create = False
        self._on_turn_complete: Callable[[], Any] | None = None

    def set_turn_complete_hook(self, hook: Callable[[], Any] | None) -> None:
        self._on_turn_complete = hook

    async def start(self, instructions: str, tools: list[dict]) -> None:
        import websockets

        key = (os.getenv("XAI_API_KEY") or "").strip()
        if not key:
            await self.on_message("error", {"text": "XAI_API_KEY missing"})
            raise RuntimeError("XAI_API_KEY missing")
        model = os.getenv("VOICE_MODEL") or "grok-voice-latest"
        voice = os.getenv("VOICE_ID") or "eve"
        url = f"wss://api.x.ai/v1/realtime?model={model}"
        self._ws = await websockets.connect(
            url,
            additional_headers={"Authorization": f"Bearer {key}"},
            max_size=8 * 1024 * 1024,
        )
        # Audio field names aligned with OpenAI-style realtime / xAI voice agent docs.
        session = {
            "type": "session.update",
            "session": {
                "instructions": instructions,
                "voice": voice,
                "tools": tools,
                "turn_detection": None,
                "audio": {
                    "input": {"format": {"type": "audio/pcm", "rate": 24000}},
                    "output": {"format": {"type": "audio/pcm", "rate": 24000}},
                },
                "reasoning": {"effort": os.getenv("VOICE_REASONING_EFFORT") or "none"},
            },
        }
        # Also send legacy flat fields some deployments expect
        session["session"]["input_audio_format"] = "pcm16"
        session["session"]["output_audio_format"] = "pcm16"
        await self._ws.send(json.dumps(session))
        self._reader = asyncio.create_task(self._read_loop())
        log.info("voice", "voice.session.open", "grok", provider="grok")

    async def _read_loop(self) -> None:
        assert self._ws is not None
        try:
            async for raw in self._ws:
                if self._closed:
                    break
                try:
                    msg = json.loads(raw)
                except json.JSONDecodeError:
                    continue
                await self._handle_server_event(msg)
        except Exception as exc:
            if not self._closed:
                log.error("voice", "voice.error", str(exc), exc=exc)
                await self.on_message("error", {"text": str(exc)})

    def _reset_turn(self) -> None:
        self._turn_fn_calls = 0
        self._turn_fn_done = 0
        self._turn_response_done = False
        self._turn_needs_create = False

    async def _maybe_finish_tool_turn(self) -> None:
        # TZ M9: after several function calls, send all outputs then ONE response.create
        if (
            self._turn_needs_create
            and self._turn_response_done
            and self._turn_fn_done >= self._turn_fn_calls
            and self._turn_fn_calls > 0
        ):
            await self.response_create()
            self._reset_turn()
            if self._on_turn_complete:
                result = self._on_turn_complete()
                if asyncio.iscoroutine(result) or asyncio.isfuture(result):
                    await result

    async def _handle_server_event(self, msg: dict) -> None:
        typ = msg.get("type") or ""
        if typ in ("response.output_audio.delta", "response.audio.delta"):
            delta = msg.get("delta") or msg.get("audio") or ""
            if delta:
                await self.on_message("audio", {"pcm16": delta})
            return
        if typ in ("response.output_audio_transcript.delta", "response.audio_transcript.delta"):
            return
        if typ in (
            "response.output_audio_transcript.done",
            "response.audio_transcript.done",
            "response.output_text.done",
        ):
            text = msg.get("transcript") or msg.get("text") or ""
            if text:
                await self.on_message("transcript", {"text": text})
            return
        if typ in ("response.output_item.added", "response.output_item.done"):
            item = msg.get("item") or {}
            if item.get("type") == "function_call":
                call_id = item.get("call_id") or item.get("id") or ""
                name = item.get("name") or ""
                if call_id and name:
                    self._pending_fn_names[call_id] = name
            return
        if typ == "response.function_call_arguments.delta":
            call_id = msg.get("call_id") or msg.get("id") or ""
            self._pending_fn_args[call_id] = self._pending_fn_args.get(call_id, "") + (msg.get("delta") or "")
            return
        if typ == "response.function_call_arguments.done":
            call_id = msg.get("call_id") or ""
            name = msg.get("name") or self._pending_fn_names.get(call_id) or ""
            args_raw = msg.get("arguments") or self._pending_fn_args.pop(call_id, "{}")
            try:
                arguments = json.loads(args_raw) if isinstance(args_raw, str) else (args_raw or {})
            except json.JSONDecodeError:
                arguments = {}
            self._turn_fn_calls += 1
            await self.on_message(
                "function_call",
                {"call_id": call_id, "name": name, "arguments": arguments},
            )
            return
        if typ == "response.done":
            self._turn_response_done = True
            await self.on_message("response_done", {})
            await self._maybe_finish_tool_turn()
            return
        if typ == "error" or typ == "response.error":
            err = msg.get("error") or msg
            text = err.get("message") if isinstance(err, dict) else str(err)
            await self.on_message("error", {"text": text})
            return

    async def mark_function_output_sent(self) -> None:
        self._turn_fn_done += 1
        self._turn_needs_create = True
        await self._maybe_finish_tool_turn()
        # Fallback if response.done is delayed/missing
        if self._turn_needs_create and self._turn_fn_done >= self._turn_fn_calls:

            async def _deferred() -> None:
                await asyncio.sleep(0.2)
                if self._turn_needs_create and self._turn_fn_done >= self._turn_fn_calls:
                    self._turn_response_done = True
                    await self._maybe_finish_tool_turn()

            asyncio.create_task(_deferred())

    async def append_audio(self, b64: str) -> None:
        if not self._ws:
            return
        await self._ws.send(json.dumps({"type": "input_audio_buffer.append", "audio": b64}))

    async def commit(self) -> None:
        if not self._ws:
            return
        self._reset_turn()
        await self._ws.send(json.dumps({"type": "input_audio_buffer.commit"}))
        await self._ws.send(json.dumps({"type": "response.create"}))

    async def clear_input(self) -> None:
        if not self._ws:
            return
        await self._ws.send(json.dumps({"type": "input_audio_buffer.clear"}))

    async def send_function_output(self, call_id: str, output: dict) -> None:
        if not self._ws:
            return
        await self._ws.send(
            json.dumps(
                {
                    "type": "conversation.item.create",
                    "item": {
                        "type": "function_call_output",
                        "call_id": call_id,
                        "output": json.dumps(output, ensure_ascii=False),
                    },
                }
            )
        )

    async def response_create(self) -> None:
        if not self._ws:
            return
        await self._ws.send(json.dumps({"type": "response.create"}))

    async def send_event_text(self, text: str) -> None:
        if not self._ws:
            return
        await self._ws.send(
            json.dumps(
                {
                    "type": "conversation.item.create",
                    "item": {
                        "type": "message",
                        "role": "user",
                        "content": [{"type": "input_text", "text": f"EVENT: {text}"}],
                    },
                }
            )
        )
        await self.response_create()

    async def close(self) -> None:
        self._closed = True
        if self._reader:
            self._reader.cancel()
        if self._ws:
            try:
                await self._ws.close()
            except Exception:
                pass
        self._ws = None
        log.info("voice", "voice.session.close", "grok")


class MazedVoice(VoiceProvider):
    """
    Adapter for VOICE_PROVIDER=mazed.
    Without Mazed docs/key at build time we implement variant-2 style loop
    (STT → Grok text tools → TTS) when MAZED_BASE_URL looks like REST,
    and raise a clear error if Mazed is selected but not configured.
    """

    def __init__(self, on_message: OnMessage):
        self.on_message = on_message
        self._instructions = ""
        self._tools: list[dict] = []
        self._pcm_buf = bytearray()
        self._configured = bool((os.getenv("MAZED_API_KEY") or "").strip())

    async def start(self, instructions: str, tools: list[dict]) -> None:
        self._instructions = instructions
        self._tools = tools
        if not self._configured:
            await self.on_message(
                "error",
                {
                    "text": "VOICE_PROVIDER=mazed but MAZED_API_KEY/MAZED_BASE_URL not set; use grok or configure Mazed."
                },
            )
            raise RuntimeError("Mazed not configured")
        # Probe documented later in buildlog — for now announce connected; commit path uses REST fallback.
        log.info("voice", "voice.session.open", "mazed (REST-fallback adapter)", provider="mazed")
        await self.on_message("transcript", {"text": ""})

    async def append_audio(self, b64: str) -> None:
        try:
            self._pcm_buf.extend(base64.b64decode(b64))
        except Exception:
            pass

    async def commit(self) -> None:
        # Variant 2: PCM → WAV → prefer Grok STT (honest) until Mazed STT path is known,
        # then chat_json / tool loop is handled by caller via function_call emulation.
        pcm = bytes(self._pcm_buf)
        self._pcm_buf.clear()
        if not pcm:
            return
        wav = _pcm16_to_wav(pcm, 24000)
        try:
            from app.grok import chat_json, transcribe, tts

            text = await transcribe(wav)
            if text:
                await self.on_message("transcript", {"text": text})
            # Ask Grok text model which tool to call (simple heuristic via chat_json)
            plan = await chat_json(
                "voice_mazed_plan",
                self._instructions
                + " Return JSON {\"name\": tool name or null, \"arguments\": object, \"say\": string}.",
                {"user_text": text, "tools": [t.get("name") for t in self._tools]},
                fast=True,
            )
            name = plan.get("name")
            if name:
                await self.on_message(
                    "function_call",
                    {
                        "call_id": "mazed-local",
                        "name": name,
                        "arguments": plan.get("arguments") or {},
                        "local_say": plan.get("say"),
                    },
                )
            else:
                say = plan.get("say") or text
                audio = await tts(say)
                # Browser expects pcm16; if mp3, skip raw audio and send transcript only
                await self.on_message("transcript", {"text": say})
                log.warn("voice", "voice.mazed.tts", "mp3 not streamed as pcm; client may use /api/voice/tts")
        except Exception as exc:
            await self.on_message("error", {"text": str(exc)})

    async def send_event_text(self, text: str) -> None:
        try:
            from app.grok import tts

            say = text if len(text) < 180 else text[:177] + "…"
            await self.on_message("transcript", {"text": say})
            await tts(say)  # warm / validate; pcm streaming not available for mp3
        except Exception as exc:
            await self.on_message("error", {"text": str(exc)})

    async def send_function_output(self, call_id: str, output: dict) -> None:
        say = (output or {}).get("say") or ""
        if say:
            await self.on_message("transcript", {"text": say})

    async def response_create(self) -> None:
        return

    async def clear_input(self) -> None:
        self._pcm_buf.clear()

    async def close(self) -> None:
        self._pcm_buf.clear()
        log.info("voice", "voice.session.close", "mazed")


def _pcm16_to_wav(pcm: bytes, rate: int = 24000) -> bytes:
    import struct
    import io

    data_size = len(pcm)
    buf = io.BytesIO()
    buf.write(b"RIFF")
    buf.write(struct.pack("<I", 36 + data_size))
    buf.write(b"WAVEfmt ")
    buf.write(struct.pack("<IHHIIHH", 16, 1, 1, rate, rate * 2, 2, 16))
    buf.write(b"data")
    buf.write(struct.pack("<I", data_size))
    buf.write(pcm)
    return buf.getvalue()


def voice_provider_name() -> str:
    return (os.getenv("VOICE_PROVIDER") or "grok").strip().lower() or "grok"


async def health_voice() -> str:
    """For Dev A GET /api/health — probes provider config (not a live WS hello)."""
    provider = voice_provider_name()
    if provider == "mazed":
        if not (os.getenv("MAZED_API_KEY") or "").strip():
            return "error: MAZED_API_KEY missing"
        return "ok"
    if not (os.getenv("XAI_API_KEY") or "").strip():
        return "error: XAI_API_KEY missing"
    return "ok" if provider == "grok" else f"error: unknown VOICE_PROVIDER={provider}"


def make_voice(on_message: OnMessage) -> VoiceProvider:
    provider = voice_provider_name()
    if provider == "mazed":
        return MazedVoice(on_message)
    return GrokVoice(on_message)


class VoiceSession:
    def __init__(self, browser_ws: WebSocket):
        self.browser_ws = browser_ws
        self.provider: VoiceProvider | None = None
        self.speaking = False
        self._event_queue: asyncio.Queue[str] = asyncio.Queue()
        self._event_task: asyncio.Task | None = None
        self._fn_outputs: list[tuple[str, dict]] = []
        self._audio_chunks_out = 0

    async def send_browser(self, payload: dict) -> None:
        await self.browser_ws.send_json(payload)

    async def on_provider_message(self, typ: str, payload: dict) -> None:
        if typ == "audio":
            self._audio_chunks_out += 1
            self.speaking = True
            await self.send_browser({"type": "audio", "pcm16": payload.get("pcm16")})
            await self.send_browser({"type": "status", "session": "connected", "speaking": True})
            return
        if typ == "transcript":
            text = payload.get("text") or ""
            if text:
                await self.send_browser({"type": "agent_text", "text": text})
            self.speaking = False
            await self.send_browser({"type": "status", "session": "connected", "speaking": False})
            return
        if typ == "function_call":
            await self._handle_function_call(payload)
            return
        if typ == "response_done":
            self.speaking = False
            await self.send_browser(
                {
                    "type": "status",
                    "session": "connected",
                    "speaking": False,
                    "audio_chunks": self._audio_chunks_out,
                }
            )
            return
        if typ == "error":
            log.error("voice", "voice.provider.error", payload.get("text") or "")
            await self.send_browser({"type": "error", "text": payload.get("text") or "voice error"})

    async def _handle_function_call(self, payload: dict) -> None:
        import time

        name = payload.get("name") or ""
        args = payload.get("arguments") or {}
        call_id = payload.get("call_id") or ""
        t0 = time.perf_counter()
        result = await call_tool(name, args)
        say = result.get("say") or ""
        duration_ms = int((time.perf_counter() - t0) * 1000)
        log.info(
            "voice",
            "voice.tool",
            name,
            name=name,
            args=args,
            say=say,
            duration_ms=duration_ms,
        )
        await self.send_browser({"type": "tool", "name": name, "say": say})
        if isinstance(self.provider, GrokVoice):
            await self.provider.send_function_output(call_id, result)
            # ONE response.create after all tool outputs in the turn (TZ M9)
            await self.provider.mark_function_output_sent()
        elif isinstance(self.provider, MazedVoice):
            await self.provider.send_function_output(call_id, result)

    async def start(self) -> None:
        async def _on_msg(typ: str, payload: dict):
            await self.on_provider_message(typ, payload)

        self.provider = make_voice(_on_msg)
        await self.provider.start(VOICE_INSTRUCTIONS, TOOL_SCHEMAS)
        self._event_task = asyncio.create_task(self._event_speaker())
        await self._subscribe_events()
        await self.send_browser(
            {
                "type": "status",
                "session": "connected",
                "speaking": False,
                "voice_provider": voice_provider_name(),
            }
        )

    async def _subscribe_events(self) -> None:
        try:
            from app import events  # type: ignore

            async def handler(evt: dict):
                if evt.get("speak"):
                    await self._event_queue.put(evt.get("text") or "")

            sub = getattr(events, "subscribe", None)
            if sub:
                result = sub(handler)
                await maybe_await(result)
        except Exception:
            log.warn("voice", "voice.events.unavailable", "events.subscribe missing (Dev A)")

    async def _event_speaker(self) -> None:
        while True:
            text = await self._event_queue.get()
            while self.speaking:
                await asyncio.sleep(0.05)
            if self.provider and text:
                try:
                    await self.provider.send_event_text(text)
                except Exception as exc:
                    log.warn("voice", "voice.event_speak.fail", str(exc))

    async def handle(self, msg: dict) -> None:
        typ = msg.get("type")
        if typ == "start":
            if not self.provider:
                await self.start()
            return
        if typ == "ptt_down":
            log.info("voice", "voice.ptt_down", "")
            self._audio_chunks_out = 0
            if self.provider and hasattr(self.provider, "clear_input"):
                await self.provider.clear_input()  # type: ignore
            await self.send_browser({"type": "status", "session": "connected", "speaking": False})
            return
        if typ == "audio":
            b64 = msg.get("pcm16") or ""
            if self.provider and b64:
                await self.provider.append_audio(b64)
            return
        if typ == "ptt_up":
            log.info("voice", "voice.ptt_up", "")
            if self.provider:
                await self.provider.commit()
            return
        if typ == "stop":
            await self.close()
            await self.send_browser({"type": "status", "session": "disconnected", "speaking": False})

    async def close(self) -> None:
        if self._event_task:
            self._event_task.cancel()
        if self.provider:
            await self.provider.close()
            self.provider = None


@router.websocket("/ws/voice")
async def ws_voice(ws: WebSocket):
    await ws.accept()
    session = VoiceSession(ws)
    log.info("voice", "voice.ws.accept", "")
    try:
        while True:
            raw = await ws.receive_text()
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                await ws.send_json({"type": "error", "text": "invalid json"})
                continue
            await session.handle(msg)
    except WebSocketDisconnect:
        log.info("voice", "voice.ws.disconnect", "")
    except Exception as exc:
        log.error("voice", "voice.ws.error", str(exc), exc=exc)
        try:
            await ws.send_json({"type": "error", "text": str(exc)})
        except Exception:
            pass
    finally:
        await session.close()
