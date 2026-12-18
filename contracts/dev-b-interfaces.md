# Dev B published interfaces

Dev A owns `contracts/*.json` and `contracts/README.md`. Until those land, Dev B exports:

- `app.grok.chat_json(kind, system, payload, fast=False) -> dict`
- `app.grok.transcribe(wav_bytes) -> str`
- `app.grok.tts(text) -> bytes`
- `app.grok.health_text|health_stt|health_tts() -> str` (`ok` or `error: …`)
- `app.grok.list_models() -> list[str]` (phase 0)
- `app.grok.GrokUnavailable`
- `app.executor.start|shutdown|run|confirm|busy`
- `app.tools.TOOL_FUNCTIONS` / `TOOL_SCHEMAS` / FastAPI `router` (`POST /api/tools/{name}`, voice routes)
- `app.voice_relay.router` (`WS /ws/voice`)
- `app.voice_relay.voice_provider_name() -> str`
- `app.voice_relay.health_voice() -> str` (for Dev A `/api/health`)
- `app.voice_intents.handle(text, mode) -> tool call plan`

Wire in Dev A `main.py`:

```python
from app.tools import router as tools_router
from app.voice_relay import router as voice_router
app.include_router(tools_router)
app.include_router(voice_router)
# lifespan: await executor.start(); ... await executor.shutdown()
```
