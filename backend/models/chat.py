"""Chat message models for LLM communication."""

from typing import Literal, Optional
from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    """A single chat message in a conversation."""
    role: Literal["system", "user", "assistant"]
    content: str
    name: Optional[str] = None