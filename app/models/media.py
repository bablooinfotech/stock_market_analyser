from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum

class MediaType(str, Enum):
    photos = "photos"
    videos = "videos"
    audio = "audio"

class MediaFor(str, Enum):
    general = "general"
    profile = "profile"
    fight = "fight"
    travel = "travel"
    chat = "chat"
    call = "call"
    meet = "meet"

class MediaCreate(BaseModel):
    title: str = Field(min_length=2, max_length=100)
    description: Optional[str] = Field(default=None, max_length=500)
    type: MediaType
    media_for: MediaFor

class MediaResponse(BaseModel):
    id: str
    title: str
    description: Optional[str]
    type: MediaType
    url: str
    user_id: str
    media_for: Optional[str]
    
class MediaListResponse(BaseModel):
    media: list[MediaResponse]
    total: Optional[int] = None
