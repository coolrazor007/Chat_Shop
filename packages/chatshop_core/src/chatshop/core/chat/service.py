from __future__ import annotations

from typing import List
from .ports import LLMPort, ChatRepoPort
from .schemas import ChatRequestDTO, ChatResponseDTO, MessageDTO


class ChatService:
    def __init__(self, llm: LLMPort, repo: ChatRepoPort) -> None:
        self.llm = llm
        self.repo = repo

    async def chat(self, request: ChatRequestDTO) -> ChatResponseDTO:
        """
        Orchestrate a chat turn:
        - Ensure conversation exists (create if not provided)
        - Persist inbound messages
        - Call LLM to generate assistant response
        - Persist assistant message
        - Return ChatResponseDTO
        """
        conversation_id = request.conversation_id or await self.repo.create_conversation()

        # Persist inbound messages
        for msg in request.messages:
            await self.repo.save_message(conversation_id, msg)

        # Generate assistant message
        assistant_msg = await self.llm.generate(request.messages)

        # Enforce role on the assistant message
        if assistant_msg.role != "assistant":
            assistant_msg = MessageDTO(
                role="assistant",
                content=assistant_msg.content,
                created_at=assistant_msg.created_at,
            )

        # Persist assistant message
        await self.repo.save_message(conversation_id, assistant_msg)

        return ChatResponseDTO(conversation_id=conversation_id, message=assistant_msg)