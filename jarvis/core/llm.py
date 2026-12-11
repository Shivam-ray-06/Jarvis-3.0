import json
import os
import httpx
from typing import List, Dict, Any, Optional, Generator
from jarvis.core.config import settings


class LLMClient:
    """Unified LLM client supporting Gemini, OpenAI-compatible APIs, and local Ollama."""
    
    def __init__(
        self,
        provider: Optional[str] = None,
        model_name: Optional[str] = None,
        host: Optional[str] = None,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
    ):
        self.provider = (provider or settings.LLM_PROVIDER).lower()
        self.model_name = model_name or settings.PRIMARY_MODEL
        self.host = host or settings.OLLAMA_HOST
        
        # Resolve API keys
        if self.provider == "gemini":
            self.api_key = (
                api_key or settings.GEMINI_API_KEY or settings.GOOGLE_API_KEY or
                os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
            )
            self.base_url = base_url or "https://generativelanguage.googleapis.com/v1beta/openai/"
        else:
            self.api_key = api_key or settings.OPENAI_API_KEY or os.environ.get("OPENAI_API_KEY")
            self.base_url = base_url or settings.OPENAI_BASE_URL
            
        self.timeout = 60.0

    def chat(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        stream: bool = False
    ) -> Any:
        """Send chat request to Gemini, OpenAI-compatible provider, or local Ollama."""
        if self.provider == "gemini":
            return self._chat_gemini(messages, tools, stream=stream)
        elif self.provider == "openai" or (self.api_key and self.provider != "ollama"):
            return self._chat_openai(messages, tools, stream=stream)
        else:
            return self._chat_ollama(messages, tools, stream=stream)

    def _chat_gemini(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        stream: bool = False
    ) -> Any:
        """Executes chat against Google Gemini via its official OpenAI-compatible endpoint."""
        if not self.api_key:
            err_msg = (
                "Gemini Provider Active: GEMINI_API_KEY is not set.\n"
                "Please add your Gemini API key to the .env file:\n"
                "GEMINI_API_KEY=your_actual_key_here\n\n"
                "(Get a free Gemini API key at: https://aistudio.google.com/)"
            )
            if stream:
                def _err_stream():
                    yield err_msg
                return _err_stream()
            return {"role": "assistant", "content": err_msg}

        return self._chat_openai_endpoint(
            messages=messages,
            tools=tools,
            stream=stream,
            api_key=self.api_key,
            base_url=self.base_url or "https://generativelanguage.googleapis.com/v1beta/openai/",
            provider_label="Gemini"
        )

    def _chat_openai(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        stream: bool = False
    ) -> Any:
        """Executes chat against standard OpenAI / Groq / OpenRouter."""
        return self._chat_openai_endpoint(
            messages=messages,
            tools=tools,
            stream=stream,
            api_key=self.api_key or "sk-placeholder",
            base_url=self.base_url or "https://api.openai.com/v1",
            provider_label="OpenAI"
        )

    def _chat_openai_endpoint(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        stream: bool = False,
        api_key: str = "",
        base_url: str = "",
        provider_label: str = "Cloud LLM"
    ) -> Any:
        try:
            import importlib
            openai_module = importlib.import_module("openai")
            OpenAI = openai_module.OpenAI
            client = OpenAI(api_key=api_key, base_url=base_url)
        except (ImportError, ModuleNotFoundError):
            err_msg = "Error: 'openai' package is not installed. Install via `pip install openai`."
            if stream:
                def _err_stream():
                    yield err_msg
                return _err_stream()
            return {"role": "assistant", "content": err_msg}

        kwargs: Dict[str, Any] = {
            "model": self.model_name,
            "messages": messages,
            "stream": stream,
        }
        if tools:
            kwargs["tools"] = tools

        try:
            if stream:
                return self._stream_openai(client, kwargs)
            else:
                resp = client.chat.completions.create(**kwargs)
                choice = resp.choices[0].message
                res_dict: Dict[str, Any] = {
                    "role": "assistant",
                    "content": choice.content or "",
                }
                if choice.tool_calls:
                    res_dict["tool_calls"] = [
                        {
                            "id": tc.id,
                            "function": {
                                "name": tc.function.name,
                                "arguments": json.loads(tc.function.arguments) if isinstance(tc.function.arguments, str) else tc.function.arguments
                            }
                        }
                        for tc in choice.tool_calls
                    ]
                return res_dict
        except Exception as e:
            err_msg = f"Error with {provider_label} provider ({self.model_name}): {e}"
            if stream:
                def _err_stream():
                    yield err_msg
                return _err_stream()
            return {"role": "assistant", "content": err_msg}

    def _stream_openai(self, client: Any, kwargs: Dict[str, Any]) -> Generator[str, None, None]:
        response = client.chat.completions.create(**kwargs)
        for chunk in response:
            if chunk.choices and chunk.choices[0].delta:
                delta = chunk.choices[0].delta
                if delta.content:
                    yield delta.content

    def _chat_ollama(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        stream: bool = False
    ) -> Any:
        url = f"{self.host.rstrip('/')}/api/chat"
        payload: Dict[str, Any] = {
            "model": self.model_name,
            "messages": messages,
            "stream": stream,
        }
        if tools:
            payload["tools"] = tools

        try:
            if stream:
                return self._stream_ollama(url, payload)
            else:
                with httpx.Client(timeout=self.timeout) as client:
                    response = client.post(url, json=payload)
                    response.raise_for_status()
                    data = response.json()
                    return data.get("message", {"role": "assistant", "content": ""})
        except httpx.ConnectError:
            err_msg = (
                f"Error: Unable to connect to Ollama at {self.host}.\n"
                f"Ensure Ollama is running (`ollama serve` or start the Ollama app)."
            )
            if stream:
                def _err_stream():
                    yield err_msg
                return _err_stream()
            return {"role": "assistant", "content": err_msg}
        except Exception as e:
            err_msg = f"Error communicating with Ollama ({self.model_name}): {e}"
            if stream:
                def _err_stream():
                    yield err_msg
                return _err_stream()
            return {"role": "assistant", "content": err_msg}

    def _stream_ollama(self, url: str, payload: Dict[str, Any]) -> Generator[str, None, None]:
        with httpx.stream("POST", url, json=payload, timeout=self.timeout) as response:
            response.raise_for_status()
            for line in response.iter_lines():
                if not line:
                    continue
                try:
                    chunk = json.loads(line)
                    msg = chunk.get("message", {})
                    token = msg.get("content", "")
                    if token:
                        yield token
                except json.JSONDecodeError:
                    continue

    def generate_response(self, system_prompt: str, user_prompt: str) -> str:
        """Simple prompt-response helper."""
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        res = self.chat(messages, stream=False)
        return res.get("content", "")

    def chat_stream(self, messages: List[Dict[str, Any]]) -> Generator[str, None, None]:
        """Stream conversational tokens."""
        return self.chat(messages, stream=True)


# Backwards compatibility alias
LocalLLM = LLMClient
