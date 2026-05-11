from fastapi import APIRouter, Depends
from app.services.chat_service import ChatService
from app.models.chat import MessageCreate
from app.middlewares.auth import get_current_user
from app.db import db
from app.middlewares.auth import get_current_user
router = APIRouter(prefix="/chat", tags=["Chat"])
chat_service = ChatService()


@router.get("/users")
async def get_chatting_users(user=Depends(get_current_user)):
    return await chat_service.get_chatting_users(str(user["_id"]))


@router.get("/history/{user_id}")
async def get_chat(user_id: str, current=Depends(get_current_user)):
    return await chat_service.get_chat_history(current["id"], user_id)


@router.post("/send")
async def send_message(
    data: MessageCreate,
    current=Depends(get_current_user)
):
    return await chat_service.save_message(current["id"], data)