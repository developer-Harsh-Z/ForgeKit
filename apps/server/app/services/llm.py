"""
BYOK (Bring Your Own Key) LLM Router
Supports: OpenAI, Anthropic, Google Gemini, Ollama (local), FreeLLM (free API)
Uses LangChain for unified interface across all providers.
"""
import os
import json
import httpx
import logging
from pathlib import Path
from typing import AsyncGenerator
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from langchain_core.outputs import ChatGenerationChunk
from langchain_core.callbacks import AsyncCallbackManagerForLLMRun

log = logging.getLogger("forgekit.llm")

KEYS_FILE = Path(__file__).parent.parent.parent / "data" / "api_keys.json"
FREE_LLMAPI_BASE = "http://localhost:3001/v1"
OLLAMA_BASE = "http://localhost:11434"
FALLBACK_OLLAMA_MODEL = "tinyllama:latest"

FREE_LLMAPI_MODELS = [
    "google/gemini-2.0-flash-exp:free",
    "meta-llama/llama-4-scout:free",
    "deepseek/deepseek-chat-v3-0324:free",
    "qwen/qwen3-235b-a22b:free",
    "google/gemma-3-27b-it:free",
]


class BYOKRouter:
    def __init__(self):
        self._client = httpx.AsyncClient(timeout=120.0)
        self._keys: dict = {}
        self._freellmapi_up = False
        self._ollama_up = False
        self._ollama_models: list[str] = []
        self._load_keys()

    def _load_keys(self):
        try:
            if KEYS_FILE.exists():
                self._keys = json.loads(KEYS_FILE.read_text())
        except Exception:
            self._keys = {}

    def _save_keys(self):
        KEYS_FILE.parent.mkdir(parents=True, exist_ok=True)
        KEYS_FILE.write_text(json.dumps(self._keys, indent=2))

    def set_key(self, provider: str, api_key: str):
        self._keys[provider] = api_key
        self._save_keys()

    def get_keys(self) -> dict:
        return {k: (v[:8] + "..." if len(v) > 8 else v) for k, v in self._keys.items()}

    def remove_key(self, provider: str):
        self._keys.pop(provider, None)
        self._save_keys()

    async def check_providers(self):
        try:
            r = await self._client.get(f"{FREE_LLMAPI_BASE}/models", timeout=5.0)
            self._freellmapi_up = r.status_code == 200
        except Exception:
            self._freellmapi_up = False

        try:
            r = await self._client.get(f"{OLLAMA_BASE}/api/tags", timeout=5.0)
            if r.status_code == 200:
                data = r.json()
                self._ollama_models = [m["name"] for m in data.get("models", [])]
                self._ollama_up = len(self._ollama_models) > 0
            else:
                self._ollama_up = False
        except Exception:
            self._ollama_up = False

    def _detect_provider(self, model: str | None = None) -> str:
        if model:
            if model.startswith("gpt-") or model.startswith("o1") or model.startswith("o3"):
                return "openai"
            if model.startswith("claude-"):
                return "anthropic"
            if model.startswith("gemini-"):
                return "google"
            if model.startswith("/") or ":" in model:
                return "ollama"

        if self._keys.get("openai"):
            return "openai"
        if self._keys.get("anthropic"):
            return "anthropic"
        if self._keys.get("google"):
            return "google"
        if self._freellmapi_up:
            return "freellm"
        if self._ollama_up:
            return "ollama"
        return "offline"

    async def chat(
        self,
        messages: list[dict],
        model: str | None = None,
        system_prompt: str | None = None,
        provider_override: str | None = None,
    ) -> str:
        full_messages = []
        if system_prompt:
            full_messages.append({"role": "system", "content": system_prompt})
        full_messages.extend(messages)

        provider = provider_override or self._detect_provider(model)

        if provider == "openai" and self._keys.get("openai"):
            return await self._chat_openai(full_messages, model)
        if provider == "anthropic" and self._keys.get("anthropic"):
            return await self._chat_anthropic(full_messages, model)
        if provider == "google" and self._keys.get("google"):
            return await self._chat_google(full_messages, model)
        if provider == "freellm" and self._freellmapi_up:
            return await self._chat_freellm(full_messages, model)
        if provider == "ollama" and self._ollama_up:
            return await self._chat_ollama(full_messages, model)

        return self._offline_response(messages)

    async def chat_stream(
        self,
        messages: list[dict],
        model: str | None = None,
        system_prompt: str | None = None,
        provider_override: str | None = None,
    ) -> AsyncGenerator[str, None]:
        full_messages = []
        if system_prompt:
            full_messages.append({"role": "system", "content": system_prompt})
        full_messages.extend(messages)

        provider = provider_override or self._detect_provider(model)

        try:
            if provider == "openai" and self._keys.get("openai"):
                async for chunk in self._stream_openai(full_messages, model):
                    yield chunk
                return
            if provider == "anthropic" and self._keys.get("anthropic"):
                async for chunk in self._stream_anthropic(full_messages, model):
                    yield chunk
                return
            if provider == "google" and self._keys.get("google"):
                async for chunk in self._stream_google(full_messages, model):
                    yield chunk
                return
            if provider == "freellm" and self._freellmapi_up:
                async for chunk in self._stream_freellm(full_messages, model):
                    yield chunk
                return
            if provider == "ollama" and self._ollama_up:
                async for chunk in self._stream_ollama(full_messages, model):
                    yield chunk
                return
        except Exception as e:
            log.warning("Stream failed for %s: %s", provider, e)
            yield f"\n\n[Error from {provider}: {e}]"
            return

        yield self._offline_response(messages)

    async def _chat_openai(self, messages: list[dict], model: str | None) -> str:
        from openai import AsyncOpenAI
        client = AsyncOpenAI(api_key=self._keys["openai"])
        chosen = model or "gpt-4o"
        resp = await client.chat.completions.create(
            model=chosen,
            messages=[{"role": m["role"], "content": m["content"]} for m in messages],
            temperature=0.7,
        )
        return resp.choices[0].message.content or ""

    async def _stream_openai(self, messages: list[dict], model: str | None) -> AsyncGenerator[str, None]:
        from openai import AsyncOpenAI
        client = AsyncOpenAI(api_key=self._keys["openai"])
        chosen = model or "gpt-4o"
        stream = await client.chat.completions.create(
            model=chosen,
            messages=[{"role": m["role"], "content": m["content"]} for m in messages],
            temperature=0.7,
            stream=True,
        )
        async for chunk in stream:
            delta = chunk.choices[0].delta
            if delta.content:
                yield delta.content

    async def _chat_anthropic(self, messages: list[dict], model: str | None) -> str:
        from anthropic import AsyncAnthropic
        client = AsyncAnthropic(api_key=self._keys["anthropic"])
        chosen = model or "claude-sonnet-4-20250514"
        system_msg = ""
        chat_messages = []
        for m in messages:
            if m["role"] == "system":
                system_msg = m["content"]
            else:
                chat_messages.append({"role": m["role"], "content": m["content"]})
        resp = await client.messages.create(
            model=chosen,
            max_tokens=4096,
            system=system_msg if system_msg else "You are a helpful assistant.",
            messages=chat_messages,
        )
        return resp.content[0].text if resp.content else ""

    async def _stream_anthropic(self, messages: list[dict], model: str | None) -> AsyncGenerator[str, None]:
        from anthropic import AsyncAnthropic
        client = AsyncAnthropic(api_key=self._keys["anthropic"])
        chosen = model or "claude-sonnet-4-20250514"
        system_msg = ""
        chat_messages = []
        for m in messages:
            if m["role"] == "system":
                system_msg = m["content"]
            else:
                chat_messages.append({"role": m["role"], "content": m["content"]})
        async with client.messages.stream(
            model=chosen,
            max_tokens=4096,
            system=system_msg if system_msg else "You are a helpful assistant.",
            messages=chat_messages,
        ) as stream:
            async for text in stream.text_stream:
                yield text

    async def _chat_google(self, messages: list[dict], model: str | None) -> str:
        from google import genai
        client = genai.Client(api_key=self._keys["google"])
        chosen = model or "gemini-2.0-flash"
        contents = []
        for m in messages:
            role = "user" if m["role"] in ("user", "system") else "model"
            contents.append(genai.types.Content(
                role=role,
                parts=[genai.types.Part(text=m["content"])],
            ))
        resp = client.models.generate_content(model=chosen, contents=contents)
        return resp.text or ""

    async def _stream_google(self, messages: list[dict], model: str | None) -> AsyncGenerator[str, None]:
        from google import genai
        client = genai.Client(api_key=self._keys["google"])
        chosen = model or "gemini-2.0-flash"
        contents = []
        for m in messages:
            role = "user" if m["role"] in ("user", "system") else "model"
            contents.append(genai.types.Content(
                role=role,
                parts=[genai.types.Part(text=m["content"])],
            ))
        resp = client.models.generate_content_stream(model=chosen, contents=contents)
        for chunk in resp:
            if chunk.text:
                yield chunk.text

    async def _chat_freellm(self, messages: list[dict], model: str | None) -> str:
        chosen = model or FREE_LLMAPI_MODELS[0]
        r = await self._client.post(
            f"{FREE_LLMAPI_BASE}/chat/completions",
            json={"model": chosen, "messages": messages, "temperature": 0.7},
        )
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]

    async def _stream_freellm(self, messages: list[dict], model: str | None) -> AsyncGenerator[str, None]:
        chosen = model or FREE_LLMAPI_MODELS[0]
        async with self._client.stream(
            "POST",
            f"{FREE_LLMAPI_BASE}/chat/completions",
            json={"model": chosen, "messages": messages, "temperature": 0.7, "stream": True},
        ) as r:
            r.raise_for_status()
            async for line in r.aiter_lines():
                if line.startswith("data: "):
                    data = line[6:]
                    if data.strip() == "[DONE]":
                        break
                    try:
                        obj = json.loads(data)
                        delta = obj["choices"][0].get("delta", {})
                        if "content" in delta:
                            yield delta["content"]
                    except (json.JSONDecodeError, KeyError, IndexError):
                        continue

    async def _chat_ollama(self, messages: list[dict], model: str | None) -> str:
        chosen = model or FALLBACK_OLLAMA_MODEL
        r = await self._client.post(
            f"{OLLAMA_BASE}/api/chat",
            json={
                "model": chosen,
                "messages": [{"role": m["role"], "content": m["content"]} for m in messages],
                "stream": False,
            },
        )
        r.raise_for_status()
        return r.json()["message"]["content"]

    async def _stream_ollama(self, messages: list[dict], model: str | None) -> AsyncGenerator[str, None]:
        chosen = model or FALLBACK_OLLAMA_MODEL
        async with self._client.stream(
            "POST",
            f"{OLLAMA_BASE}/api/chat",
            json={
                "model": chosen,
                "messages": [{"role": m["role"], "content": m["content"]} for m in messages],
                "stream": True,
            },
        ) as r:
            r.raise_for_status()
            async for line in r.aiter_lines():
                if line.strip():
                    try:
                        obj = json.loads(line)
                        if "message" in obj and "content" in obj["message"]:
                            yield obj["message"]["content"]
                    except json.JSONDecodeError:
                        continue

    def _offline_response(self, messages: list[dict]) -> str:
        providers = []
        if self._keys.get("openai"):
            providers.append("OpenAI (configured)")
        if self._keys.get("anthropic"):
            providers.append("Anthropic (configured)")
        if self._keys.get("google"):
            providers.append("Google (configured)")
        if self._freellmapi_up:
            providers.append("FreeLLM (online)")
        if self._ollama_up:
            providers.append(f"Ollama (online, models: {', '.join(self._ollama_models)})")

        return (
            "No LLM provider is available. Configure an API key in Settings.\n\n"
            f"Configured providers: {', '.join(providers) if providers else 'none'}\n\n"
            "To enable AI:\n"
            "1. Open Settings (gear icon) and add an API key\n"
            "2. Or start Ollama: `ollama pull llama3.2`\n"
            "3. Or start FreeLLM: `docker run -p 3001:3001 tashfeenahmed/freellmapi`"
        )

    @property
    def status(self) -> dict:
        return {
            "freellmapi": {
                "available": self._freellmapi_up,
                "models": FREE_LLMAPI_MODELS if self._freellmapi_up else [],
            },
            "ollama": {
                "available": self._ollama_up,
                "models": self._ollama_models,
                "fallback_model": FALLBACK_OLLAMA_MODEL,
            },
            "openai": {
                "available": bool(self._keys.get("openai")),
                "configured": bool(self._keys.get("openai")),
            },
            "anthropic": {
                "available": bool(self._keys.get("anthropic")),
                "configured": bool(self._keys.get("anthropic")),
            },
            "google": {
                "available": bool(self._keys.get("google")),
                "configured": bool(self._keys.get("google")),
            },
            "active_provider": self._detect_provider(),
        }

    async def close(self):
        await self._client.aclose()


llm = BYOKRouter()
