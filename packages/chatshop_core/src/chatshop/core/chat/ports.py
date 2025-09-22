from __future__ import annotations

from typing import Protocol, List
from .schemas import MessageDTO


class LLMPort(Protocol):
    async def generate(self, messages: List[MessageDTO]) -> MessageDTO:
        """
        Generate the next assistant message given the conversation history.
        """
        ...
 

class ChatRepoPort(Protocol):
    async def create_conversation(self) -> str:
        """
        Create a new conversation and return its ID.
        """
        ...
 
    async def save_message(self, conversation_id: str, message: MessageDTO) -> None:
        """
        Persist a message in a conversation.
        """
        ...