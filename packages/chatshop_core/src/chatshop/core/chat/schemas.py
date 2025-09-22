from __future__ import annotations
from typing import List, Literal, Optional
from pydantic import BaseModel
from datetime import datetime

class MessageDTO(BaseModel):
    role: Literal["system","user","assistant"]
    content: str
    created_at: Optional[datetime] = None

class ChatRequestDTO(BaseModel):
    conversation_id: Optional[str] = None
    messages: List[MessageDTO]

class ChatResponseDTO(BaseModel):
    conversation_id: Optional[str] = None
    message: MessageDTO