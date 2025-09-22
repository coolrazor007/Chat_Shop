from fastapi.testclient import TestClient
from chatshop.api.main import app
from chatshop.api.dependencies import get_chat_service
from chatshop.core.chat.schemas import ChatResponseDTO, MessageDTO

class FakeChatService:
    async def chat(self, request):
        return ChatResponseDTO(conversation_id="c-1", message=MessageDTO(role="assistant", content="hi"))

def test_chat_endpoint_override_dependency():
    client = TestClient(app)
    app.dependency_overrides[get_chat_service] = lambda: FakeChatService()
    try:
        r = client.post("/v1/chat", json={"messages": [{"role": "user", "content": "Hello"}]})
        assert r.status_code == 200
        data = r.json()
        assert data["conversation_id"] == "c-1"
        assert data["message"]["role"] == "assistant"
        assert data["message"]["content"] == "hi"
    finally:
        app.dependency_overrides.clear()
