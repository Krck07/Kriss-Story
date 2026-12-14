"""LLM Service - Multi-backend support for local AI endpoints."""

import asyncio
import json
import logging
import time
from abc import ABC, abstractmethod
from typing import Any, AsyncGenerator, Dict, List, Optional, Union
from uuid import uuid4

import httpx
from pydantic import BaseModel

from backend.config import get_settings
from backend.models.story import LLMResponse
from backend.models.chat import ChatMessage

logger = logging.getLogger(__name__)


class ModelInfo(BaseModel):
    """Information about an available model."""
    name: str
    size: Optional[str] = None
    format: Optional[str] = None
    family: Optional[str] = None
    parameter_size: Optional[str] = None
    quantization_level: Optional[str] = None


class LLMBackend(ABC):
    """Abstract base class for LLM backends."""

    def __init__(self, base_url: str, api_key: str = "", timeout: int = 120):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=timeout,
            headers={"Authorization": f"Bearer {api_key}"} if api_key else {}
        )

    @abstractmethod
    async def list_models(self) -> List[ModelInfo]:
        """List available models."""
        pass

    @abstractmethod
    async def chat_completion(
        self,
        messages: List[ChatMessage],
        model: str,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        stream: bool = False,
        **kwargs
    ) -> Union[LLMResponse, AsyncGenerator[str, None]]:
        """Generate a chat completion."""
        pass

    @abstractmethod
    async def count_tokens(self, text: str, model: str) -> int:
        """Count tokens in text."""
        pass

    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()


class OllamaBackend(LLMBackend):
    """Ollama backend implementation."""

    async def list_models(self) -> List[ModelInfo]:
        try:
            response = await self.client.get("/api/tags")
            response.raise_for_status()
            data = response.json()
            return [
                ModelInfo(
                    name=model["name"],
                    size=str(model.get("size", "")),
                    format=model.get("details", {}).get("format"),
                    family=model.get("details", {}).get("family"),
                    parameter_size=model.get("details", {}).get("parameter_size"),
                    quantization_level=model.get("details", {}).get("quantization_level"),
                )
                for model in data.get("models", [])
            ]
        except Exception as e:
            logger.error(f"Ollama list_models error: {e}")
            return []

    async def chat_completion(
        self,
        messages: List[ChatMessage],
        model: str,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        stream: bool = False,
        **kwargs
    ) -> Union[LLMResponse, AsyncGenerator[str, None]]:
        # Convert to Ollama format
        ollama_messages = [
            {"role": msg.role, "content": msg.content}
            for msg in messages
        ]

        payload = {
            "model": model,
            "messages": ollama_messages,
            "stream": stream,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            },
            "format": "json"  # Request JSON output
        }

        if stream:
            return self._stream_chat(payload)
        else:
            return await self._non_stream_chat(payload)

    async def _non_stream_chat(self, payload: Dict) -> LLMResponse:
        response = await self.client.post("/api/chat", json=payload)
        response.raise_for_status()
        data = response.json()

        # Parse the response content as JSON
        content = data.get("message", {}).get("content", "{}")
        try:
            parsed = json.loads(content)
            return LLMResponse(**parsed)
        except json.JSONDecodeError:
            # Fallback: wrap as narration
            return LLMResponse(narration=content)

    async def _stream_chat(self, payload: Dict) -> AsyncGenerator[str, None]:
        async with self.client.stream("POST", "/api/chat", json=payload) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if line:
                    try:
                        data = json.loads(line)
                        content = data.get("message", {}).get("content", "")
                        if content:
                            yield content
                    except json.JSONDecodeError:
                        continue

    async def count_tokens(self, text: str, model: str) -> int:
        # Ollama doesn't have a token count endpoint, estimate
        return len(text) // 4


class LMStudioBackend(LLMBackend):
    """LM Studio backend implementation (OpenAI-compatible)."""

    async def list_models(self) -> List[ModelInfo]:
        try:
            response = await self.client.get("/models")
            response.raise_for_status()
            data = response.json()
            return [
                ModelInfo(name=model["id"])
                for model in data.get("data", [])
            ]
        except Exception as e:
            logger.error(f"LM Studio list_models error: {e}")
            return []

    async def chat_completion(
        self,
        messages: List[ChatMessage],
        model: str,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        stream: bool = False,
        **kwargs
    ) -> Union[LLMResponse, AsyncGenerator[str, None]]:
        payload = {
            "model": model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": stream,
            "response_format": {"type": "json_object"},
        }

        if stream:
            return self._stream_chat(payload)
        else:
            return await self._non_stream_chat(payload)

    async def _non_stream_chat(self, payload: Dict) -> LLMResponse:
        response = await self.client.post("/chat/completions", json=payload)
        response.raise_for_status()
        data = response.json()

        content = data["choices"][0]["message"]["content"]
        try:
            parsed = json.loads(content)
            return LLMResponse(**parsed)
        except json.JSONDecodeError:
            return LLMResponse(narration=content)

    async def _stream_chat(self, payload: Dict) -> AsyncGenerator[str, None]:
        async with self.client.stream("POST", "/chat/completions", json=payload) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if line.startswith("data: "):
                    data_str = line[6:]
                    if data_str.strip() == "[DONE]":
                        break
                    try:
                        data = json.loads(data_str)
                        content = data["choices"][0]["delta"].get("content", "")
                        if content:
                            yield content
                    except json.JSONDecodeError:
                        continue

    async def count_tokens(self, text: str, model: str) -> int:
        try:
            response = await self.client.post("/tokenize", json={"content": text})
            response.raise_for_status()
            data = response.json()
            return len(data.get("tokens", []))
        except Exception:
            return len(text) // 4


class CustomBackend(LLMBackend):
    """Generic OpenAI-compatible backend."""

    async def list_models(self) -> List[ModelInfo]:
        try:
            response = await self.client.get("/models")
            response.raise_for_status()
            data = response.json()
            return [ModelInfo(name=model["id"]) for model in data.get("data", [])]
        except Exception:
            return []

    async def chat_completion(
        self,
        messages: List[ChatMessage],
        model: str,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        stream: bool = False,
        **kwargs
    ) -> Union[LLMResponse, AsyncGenerator[str, None]]:
        payload = {
            "model": model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": stream,
            "response_format": {"type": "json_object"},
        }

        if stream:
            return self._stream_chat(payload)
        else:
            return await self._non_stream_chat(payload)

    async def _non_stream_chat(self, payload: Dict) -> LLMResponse:
        response = await self.client.post("/chat/completions", json=payload)
        response.raise_for_status()
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        try:
            return LLMResponse(**json.loads(content))
        except json.JSONDecodeError:
            return LLMResponse(narration=content)

    async def _stream_chat(self, payload: Dict) -> AsyncGenerator[str, None]:
        async with self.client.stream("POST", "/chat/completions", json=payload) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if line.startswith("data: "):
                    data_str = line[6:]
                    if data_str.strip() == "[DONE]":
                        break
                    try:
                        data = json.loads(data_str)
                        content = data["choices"][0]["delta"].get("content", "")
                        if content:
                            yield content
                    except json.JSONDecodeError:
                        continue

    async def count_tokens(self, text: str, model: str) -> int:
        return len(text) // 4


class LLMService:
    """Main LLM service managing multiple backends."""

    def __init__(self):
        self.settings = get_settings()
        self.backends: Dict[str, LLMBackend] = {}
        self._initialize_backends()

    def _initialize_backends(self):
        """Initialize configured backends."""
        for name, config in self.settings.llm.backends.items():
            if not config.base_url:
                continue

            if name == "ollama":
                self.backends[name] = OllamaBackend(config.base_url, config.api_key, config.timeout)
            elif name == "lm_studio":
                self.backends[name] = LMStudioBackend(config.base_url, config.api_key, config.timeout)
            elif name == "custom":
                self.backends[name] = CustomBackend(config.base_url, config.api_key, config.timeout)
            else:
                # Default to custom/OpenAI-compatible
                self.backends[name] = CustomBackend(config.base_url, config.api_key, config.timeout)

        logger.info(f"Initialized {len(self.backends)} LLM backends: {list(self.backends.keys())}")

    def get_backend(self, name: Optional[str] = None) -> LLMBackend:
        """Get a backend by name, or the default."""
        name = name or self.settings.llm.default_backend
        if name not in self.backends:
            raise ValueError(f"Backend '{name}' not configured. Available: {list(self.backends.keys())}")
        return self.backends[name]

    async def list_all_models(self) -> Dict[str, List[ModelInfo]]:
        """List models from all backends."""
        results = {}
        for name, backend in self.backends.items():
            try:
                results[name] = await backend.list_models()
            except Exception as e:
                logger.error(f"Error listing models for {name}: {e}")
                results[name] = []
        return results

    async def chat_completion(
        self,
        messages: List[ChatMessage],
        backend: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        stream: bool = False,
    ) -> Union[LLMResponse, AsyncGenerator[str, None]]:
        """Generate a chat completion using the specified backend."""
        backend_instance = self.get_backend(backend)
        model = model or self.settings.llm.backends[backend or self.settings.llm.default_backend].default_model

        if not model:
            raise ValueError("No model specified and no default model configured")

        return await backend_instance.chat_completion(
            messages=messages,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=stream,
        )

    async def count_tokens(self, text: str, backend: Optional[str] = None, model: Optional[str] = None) -> int:
        """Count tokens using the specified backend."""
        backend_instance = self.get_backend(backend)
        model = model or self.settings.llm.backends[backend or self.settings.llm.default_backend].default_model
        return await backend_instance.count_tokens(text, model)

    async def close(self):
        """Close all backend connections."""
        for backend in self.backends.values():
            await backend.close()


# Singleton instance
_llm_service: Optional[LLMService] = None


def get_llm_service() -> LLMService:
    """Get the global LLM service instance."""
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service