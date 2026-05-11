from app.db import db
from datetime import datetime
from bson import ObjectId
from fastapi import HTTPException
class ChatService:

    async def save_message(self, sender_id, data):
        msg = {
            "sender_id": str(sender_id),
            "receiver_id": str(data.receiver_id),
            "message": data.message,
            "media_url": data.media_url,
            "created_at": datetime.utcnow()
        }

        result = await db.chat_messages.insert_one(msg)

        # ✅ RETURN CLEAN SERIALIZED OBJECT
        return {
            "id": str(result.inserted_id),
            "sender_id": msg["sender_id"],
            "receiver_id": msg["receiver_id"],
            "message": msg["message"],
            "media_url": msg["media_url"],
            "created_at": msg["created_at"].isoformat()
        }

    async def get_chat_history(self, user_id, other_user_id):
        messages = []

        cursor = db.chat_messages.find({
            "$or": [
                {"sender_id": user_id, "receiver_id": other_user_id},
                {"sender_id": other_user_id, "receiver_id": user_id}
            ]
        }).sort("created_at", 1)

        async for msg in cursor:
            msg["id"] = str(msg["_id"])
            del msg["_id"]
            messages.append(msg)

        return messages
    
    async def get_chatting_users(self, user_id: str):
        try:
            if not user_id:
                raise HTTPException(status_code=403, detail="Forbidden")

            users = await db.users.find(
                {"_id": {"$ne": ObjectId(user_id)}}  # exclude current user
            ).to_list(length=1000)  # required for async

            # convert ObjectId to string
            for user in users:
                user["_id"] = str(user["_id"])
                del user["password"]

            return users

        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Error: {str(e)}")