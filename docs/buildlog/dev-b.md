# Dev B build log

## Assumptions (repo was docs-only on start)

- Dev A modules (`store`, `events`, `logs`, `learner`, `rules`, `policy`, `exam`, `trust`, `domain`, `main`) are **not** in the repo yet.
- Dev B ships its owned modules plus soft imports via `app/_compat.py`. Tools return `say` + `error: missing_dev_a` when cores are absent.
- Domain labels for the executor fall back to TZ §6.1 OrderDesk config if `domains/support.json` is missing.
- Mazed docs/key were not available at implementation time → `VOICE_PROVIDER` defaults to `grok`; `MazedVoice` implements the adapter interface and a REST-style fallback path. Set `MAZED_API_KEY` + `MAZED_BASE_URL` when the stand provides them.
- Published interfaces for Dev A wiring: `contracts/dev-b-interfaces.md`.

## How to run (Dev B slice)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
# create .env (never commit):
# XAI_API_KEY=...
# GROK_MODEL=...
# GROK_MODEL_FAST=...
# VOICE_MODEL=grok-voice-latest
# VOICE_ID=eve
# VOICE_PROVIDER=grok
# AGENT_WINDOW=960,0,960,1040
# LEHRLING_BASE_URL=http://127.0.0.1:8000

# Smoke Grok only (no server):
python scripts/e2e.py --smoke-grok

# Full e2e (skips cleanly if no key / no server / no OrderDesk):
python scripts/e2e.py
```

Dev A must `include_router` from `app.tools` and `app.voice_relay`, serve `/static`, and call `executor.start/shutdown` in lifespan.

### Frontend one-liners

OrderDesk (lesson mic, needed at KT1):

```html
<script src="/static/voice.js" data-mode="lesson"></script>
```

Coach voice panel:

```html
<script src="/static/voice.js" data-mode="coach"></script>
```

## Still depends on Dev A / Frontend

| Need | Owner |
|------|--------|
| `app/logs.py`, `events.py`, `store.py`, `main.py`, routes 6.6–6.9 | Dev A |
| `learner` / `rules` / `policy` / `exam` / `trust` | Dev A |
| `domains/support.json`, golden sets, `contracts/README.md` | Dev A |
| `/orderdesk` markup + `__lehrlingSnapshot` + recorder | Frontend |
| `/coach` shell that hosts voice panel | Frontend |

## M9a Mazed scout

- Status: **blocked on stand** — no Mazed key/docs in repo environment.
- Default: `VOICE_PROVIDER=grok`. Adapter classes `GrokVoice` / `MazedVoice` share the M9a interface; Mazed path uses REST-style STT→tools→TTS fallback until variant 1/2/3 is confirmed at the stand.
- Hello: deferred; record result here after stand probe.

## Gap fill (same PR, continue)

- M9: batch all `function_call_output` then **one** `response.create`; track names via `response.output_item.*`; `response.done` clears speaking.
- M10/M9a: export `voice_provider_name` + `health_voice` for Dev A `/api/health`.
- M11: e2e adds teach after 10601 + re-run ticket; runs **twice** by default (`--once` to disable).
- Phase 0: `--smoke-grok` lists models + health_text/stt/tts + ping/tts.

## Phase log

## — Фаза 0–1, M2 grok.py
- Сделано: `chat_json`, `transcribe`, `tts`, `health_*`, `list_models`, disk cache, GrokUnavailable
- Проверка: `python scripts/e2e.py --smoke-grok` (requires key); without key exits 0 skip
- Проблемы: Dev A logs/events optional via `_compat`
- Ключевые запросы: implement M2 against TZ without mocks

## — Фаза 2, M6 executor.py
- Сделано: start/shutdown, lock→409, run/confirm, label/button exact, busy wait, soft rules/policy
- Проверка: needs OrderDesk + rules from Dev A for live 10604

## — Фаза 2b / 4, voice.js + pcm-worklet + voice routes
- Сделано: lesson WAV→transcribe; coach WS PTT PCM16 24 kHz; fallback Web Speech→`/api/voice/fallback`
- Frontend: connect strings above

## — Фаза 2.5 / 3, M9 + M9a voice_relay
- Сделано: `GrokVoice` + `MazedVoice` adapters, `/ws/voice` protocol 6.8, tool execution server-side
- Mazed: adapter present; hello deferred until stand docs/key

## — Фаза 4, M10 tools + voice_intents
- Сделано: 14 tools + TOOL_SCHEMAS; HTTP `/api/tools/{name}`, voice transcribe/tts/fallback

## — Фаза 5, M11 e2e
- Сделано: scenario script with clean skips when key/server/OrderDesk absent
