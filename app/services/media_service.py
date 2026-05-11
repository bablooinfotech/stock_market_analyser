from bson import ObjectId
from datetime import datetime
from fastapi import HTTPException
from app.db import db
from app.s3_handler.s3_bucket_controller import S3Service
from app.config import settings
from app.core.redis import redis
import json
import logging
from app.models.media import MediaResponse
from typing import Union
# optional (if using signed URLs)
# from app.core.cloudfront import get_signed_url

logger = logging.getLogger(__name__)

class MediaService:
    def __init__(self):
        self.db = db
        self.s3 = S3Service()
        self.cdn = settings.CLOUDFRONT_URL

    async def upload_media(self, file, data, user) -> MediaResponse:
        logger.info(f"______________________ Uploading media for user {user['id']} with title '{data.title}' and type '{data.type.value} ______________________'")
        media_type = data.type.value

        # upload to S3
        key = self.s3.upload_file(
            file.file,
            file.filename,
            media_type
        )

        if not key:
            logger.error("Failed to upload file to S3")
            raise HTTPException(status_code=500, detail="Failed to upload media")
        
        # generate CloudFront URL
        raw_url = f"{self.cdn}/{key}"

        # 🔐 if using signed URL (recommended)
        # url = get_signed_url(raw_url)
        url = raw_url

        media_doc = {
            "title": data.title,
            "description": data.description,
            "type": media_type,
            "media_for": data.media_for,
            "url": url,
            "s3_key": key,
            "user_id": user["id"],
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }

        result = await self.db.media.insert_one(media_doc)

        if not result.inserted_id:
            logger.error("Failed to insert media document into DB")
            # attempt to clean up S3 if DB insert fails
            self.s3.delete_file(key)
            raise HTTPException(status_code=500, detail="Failed to save media metadata")
        
        # 🔥 CACHE INVALIDATION (CRITICAL)
        user_id = user["id"]

        # clear "all media" cache
        await redis.delete(f"media:{user_id}")

        # clear type-specific cache
        await redis.delete(f"media:{user_id}:type:{media_type}")
        logger.info(f"\n_____________________Media uploaded successfully with ID {result.inserted_id}. Cache invalidated for user {user_id}._______________________")
        
        return MediaResponse(
            id=str(result.inserted_id),
            title=data.title,
            description=data.description,
            type=media_type,
            url=url,
            user_id=user["id"],
            media_for=data.media_for
        )
    
    async def get_all_media(self, user) -> Union[list[MediaResponse], list]:
        cache_key = f"media:{user['id']}"
        
        logger.info(f"Fetching all media for user {user['id']}. Checking cache with key '{cache_key}'.")
        
        cached = await redis.get(cache_key)
        
        if cached:
            return json.loads(cached)

        items = []
        cursor = self.db.media.find({"user_id": user["id"]})
        if not cursor:
            logger.warning(f"\n<<<<<<<<<<<<< No media found in DB for user {user['id']}.>>>>>>>>>>>>>>")
            return items
        
        async for doc in cursor:
            doc["id"] = str(doc["_id"])
            doc["url"] = f"{self.cdn}/{doc['s3_key']}"
            del doc["_id"]
            items.append(MediaResponse(**doc))

        await redis.set(cache_key, json.dumps(items, default=str), 300)
        
        logger.info(f"\n_________________ Fetched {len(items)} media items for user {user['id']} from DB. Cached with key '{cache_key}'.__________________")
        
        return items


    async def get_media_by_type(self, media_type: str, user) -> Union[list[MediaResponse], list]:
        cache_key = f"media:{user['id']}:type:{media_type}"
        logger.info(f"\n_________________Fetching media of type '{media_type}' for user {user['id']}. Checking cache with key '{cache_key}'.__________________")
        # 🔥 check cache first
        cached = await redis.get(cache_key)
        if not cached:
            logger.info(f"Cache miss for key '{cache_key}'. Fetching from DB.")
            
        if cached:
            return json.loads(cached)

        items = []

        cursor = self.db.media.find({
            "type": media_type,
            "user_id": user["id"]
        })
        
        if not cursor:
            logger.warning(f"\n<<<<<<<<<<<<< No media of type '{media_type}' found in DB for user {user['id']}.>>>>>>>>>>>>>>")
            return items
        
        async for doc in cursor:
            doc["id"] = str(doc["_id"])
            doc["url"] = f"{self.cdn}/{doc['s3_key']}"
            del doc["_id"]
            items.append(MediaResponse(**doc))

        #  store cache
        await redis.set(cache_key, json.dumps(items, default=str), 300)
        logger.info(f"\n_________________Fetched {len(items)} media items of type '{media_type}' for user {user['id']} from DB. Cached with key '{cache_key}'.__________________")
        
        return items


    async def delete_media(self, media_id, user) -> dict:
        logger.info(f"\n_____________________Attempting to delete media with ID {media_id} for user {user['id']}_____________________")
        try:
            obj_id = ObjectId(media_id)
        except:
            raise HTTPException(status_code=400, detail="Invalid media id")

        media = await self.db.media.find_one({"_id": obj_id})

        if not media:
            logger.warning(f"\n<<<<<<<<<<<<< Media with ID {media_id} not found in DB.>>>>>>>>>>>>>>")
            raise HTTPException(status_code=404, detail="Media not found")

        if media["user_id"] != user["id"]:
            raise HTTPException(status_code=403, detail="Not allowed")

        # delete from S3
        self.s3.delete_file(media["s3_key"])

        # delete from DB
        await self.db.media.delete_one({"_id": obj_id})

        # 🔥 CLEAR CACHE
        await redis.delete(f"media:{user['id']}")
        
        logger.info(f"\n_____________________Media with ID {media_id} deleted successfully. Cache invalidated for user {user['id']}._____________________")
        
        return {"message": "Deleted successfully"}

    async def delete_multiple_media(self, media_ids: list, user) -> dict:
        logger.info(f"\n_____________________Attempting to delete multiple media items for user {user['id']} with IDs: {media_ids}_____________________")
        if not media_ids:
            return {"message": "No media to delete"}

        object_ids = []
        keys = []
        types = set()  # 🔥 track types

        for mid in media_ids:
            try:
                obj_id = ObjectId(mid)
                object_ids.append(obj_id)
            except:
                continue

        cursor = self.db.media.find({
            "_id": {"$in": object_ids},
            "user_id": user["id"]
        })

        if not cursor:
            logger.warning(f"\n<<<<<<<<<<<<< No media found in DB for the provided IDs for user {user['id']}.>>>>>>>>>>>>>>")
            return {"message": "No media found to delete"}
        
        async for doc in cursor:
            keys.append(doc["s3_key"])
            types.add(doc["type"])  # 🔥 collect types

        # delete from S3
        if not keys:
            logger.warning(f"\n<<<<<<<<<<<<< No S3 keys found for the media items to delete for user {user['id']}.>>>>>>>>>>>>>>")
            
        if keys:
            self.s3.delete_multiple(keys)

        # delete from DB
        await self.db.media.delete_many({
            "_id": {"$in": object_ids},
            "user_id": user["id"]
        })

        # 🔥 CLEAR CACHE (IMPORTANT)
        await redis.delete_pattern(f"media:{user['id']}")

        for t in types:
            await redis.delete_pattern(f"media:{user['id']}:type:{t}")
        logger.info(f"\n_____________________Deleted {len(keys)} media items for user {user['id']}. Cache invalidated._____________________")
        
        return {
            "deleted_count": len(keys),
            "message": "Media deleted successfully"
        }

    # async def get_media_by_type(self, media_type: str, user):
    #     items = []

    #     cursor = self.db.media.find({
    #         "type": media_type,
    #         "user_id": user["id"]
    #     })

    #     async for doc in cursor:
    #         doc["id"] = str(doc["_id"])
    #         doc["url"] = f"{self.cdn}/{doc['s3_key']}"  # ✅ CloudFront
    #         del doc["_id"]
    #         items.append(doc)

    #     return items

    # async def delete_media(self, media_id, user):
    #     try:
    #         obj_id = ObjectId(media_id)
    #     except:
    #         raise HTTPException(status_code=400, detail="Invalid media id")

    #     media = await self.db.media.find_one({"_id": obj_id})

    #     if not media:
    #         raise HTTPException(status_code=404, detail="Media not found")

    #     if media["user_id"] != user["id"]:
    #         raise HTTPException(status_code=403, detail="Not allowed")

    #     # delete from S3
    #     self.s3.delete_file(media["s3_key"])

    #     # delete from DB
    #     await self.db.media.delete_one({"_id": obj_id})

    #     return {"message": "Deleted successfully"}

    # async def delete_multiple_media(self, media_ids: list, user):
    #     if not media_ids:
    #         return {"message": "No media to delete"}

    #     object_ids = []
    #     keys = []

    #     for mid in media_ids:
    #         try:
    #             obj_id = ObjectId(mid)
    #             object_ids.append(obj_id)
    #         except:
    #             continue

    #     cursor = self.db.media.find({
    #         "_id": {"$in": object_ids},
    #         "user_id": user["id"]
    #     })

    #     async for doc in cursor:
    #         keys.append(doc["s3_key"])

    #     # delete from S3
    #     if keys:
    #         self.s3.delete_multiple(keys)

    #     # delete from DB
    #     await self.db.media.delete_many({
    #         "_id": {"$in": object_ids},
    #         "user_id": user["id"]
    #     })

    #     return {
    #         "deleted_count": len(keys),
    #         "message": "Media deleted successfully"
    #     }
