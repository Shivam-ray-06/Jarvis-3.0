# Jarvis 3.0

A modular AI assistant with multi-provider LLM support (Gemini, OpenAI-compatible APIs, and local Ollama), voice/wake-word capabilities, proactive briefings, and a Docker-sandboxed execution environment.

## Setup

1. **Configure environment variables**

   Copy `.env.example` to `.env` and fill in your credentials:

   ```bash
   cp .env.example .env
   ```

   At minimum, set `LLM_PROVIDER` and the corresponding API key (e.g., `GEMINI_API_KEY` for `gemini`, or `OPENAI_API_KEY` for `openai`).

2. **Model configuration**

   - `PRIMARY_MODEL`: Used for primary orchestration and complex reasoning (default: `gemini-3.8-pro`).
   - `FAST_MODEL`: Used for lightweight, low-latency tasks (default: `gemini-3.8-flash`).
   - `VISION_MODEL`: Used for vision/multimodal tasks (default: `gemini-3.8-flash`).

3. **Optional features**

   - **Voice & Wake Word**: Configure `TTS_ENABLED`, `TTS_ENGINE`, `WAKE_WORD`, and `VAD_ENABLED` in `.env`.
   - **Proactive Sentinel**: Set `PROACTIVE_DAEMON_ENABLED=true` and `BRIEFING_TIME` for scheduled briefings.
   - **Docker Sandbox**: Set `DOCKER_SANDBOX_ENABLED=true` and `DOCKER_IMAGE` for isolated code execution.

## Running Tests

```bash
pytest tests/test_jarvis.py -q
```
