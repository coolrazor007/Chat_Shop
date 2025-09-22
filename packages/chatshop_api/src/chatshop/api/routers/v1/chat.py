from fastapi import APIRouter, Depends
from chatshop.core.chat.schemas import ChatRequestDTO, ChatResponseDTO
from chatshop.core.chat.service import ChatService
from ...dependencies import get_chat_service

router = APIRouter(prefix="", tags=["chat"])

@router.post("/chat", response_model=ChatResponseDTO)
async def post_chat(req: ChatRequestDTO, svc: ChatService = Depends(get_chat_service)) -> ChatResponseDTO:
    return await svc.chat(req)
