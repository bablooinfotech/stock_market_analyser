from fastapi import APIRouter, Depends, UploadFile, File, Form
from app.models.media import MediaCreate, MediaResponse, MediaType, MediaFor
from app.services.media_service import MediaService
from app.middlewares.auth import get_current_user
from typing import List, Optional
from app.db import db
from bson import ObjectId
from app.models.media import MediaResponse
from typing import List, Union, Dict, Any
router = APIRouter(prefix="/media", tags=["Media"])

media_service = MediaService()


@router.post("/upload", response_model=MediaResponse)
async def upload(
    file: UploadFile = File(...),
    title: str = Form(...),
    description: str = Form(None),
    type: MediaType = Form(...),
    media_for: MediaFor = Form(...),
    user=Depends(get_current_user)
):
    data = MediaCreate(
        title=title,
        description=description,
        type=type,
        media_for=media_for
    )
    return await media_service.upload_media(file, data, user)


@router.get("/", response_model=List[MediaResponse])
async def get_all(user=Depends(get_current_user)):
    return await media_service.get_all_media(user)


@router.get("/type/{media_type}", response_model=List[MediaResponse])
async def get_by_type(
    media_type: MediaType,
    user=Depends(get_current_user)
):
    return await media_service.get_media_by_type(media_type.value, user)


@router.delete("/revoke/{media_id}", response_model=Dict[str, Any])
async def delete(media_id: str, user=Depends(get_current_user)):
    return await media_service.delete_media(media_id, user)


@router.delete("/revoke", response_model=Dict[str, Any])
async def revoke_all_media(user=Depends(get_current_user)):
    medias = await db.media.find({"user_id": user["id"]}).to_list(None)

    media_ids = [str(m["_id"]) for m in medias]

    return await media_service.delete_multiple_media(media_ids, user)