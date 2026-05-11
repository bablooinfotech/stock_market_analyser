from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class MessageCreate(BaseModel):
    receiver_id: str
    message: Optional[str] = None
    media_url: Optional[str] = None

class MessageResponse(BaseModel):
    id: str
    sender_id: str
    receiver_id: str
    message: Optional[str]
    media_url: Optional[str]
    created_at: datetime