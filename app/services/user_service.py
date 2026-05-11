import bcrypt
from jose import jwt
from datetime import datetime, timedelta
from bson import ObjectId
from fastapi import HTTPException
from app.db import db
from app.config import settings
from app.core.redis import redis
from app.models.user import UserResponse, UserLoginResponse, UserResponse
import logging
from typing import Union, Dict, Any

logger = logging.getLogger(__name__)
import json

class UserService:
    def __init__(self):
        self.db = db
        self.settings = settings

    async def create_user(self, user) -> UserResponse:
        logger.info(f"\n______________ Creating user: {user.email} ______________")
        existing = await self.db.users.find_one({
            "email": user.email
        })

        if existing:
            logger.warning(f"\n______________User with email {user.email} already exists ______________")
            raise HTTPException(status_code=400, detail="Email already registered")

        hashed = bcrypt.hashpw(
            user.password.encode(),
            bcrypt.gensalt()
        ).decode()

        result = await self.db.users.insert_one({
            "email": user.email,
            "password": hashed,
            "username": user.username,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "is_active": user.is_active,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        })
        logger.info(f"\n______________ User created with ID: {result.inserted_id} ______________")
        return UserResponse(
            id=str(result.inserted_id),
            email=user.email,
            username=user.username,
            first_name=user.first_name,
            last_name=user.last_name,
            is_active=user.is_active
        )

    async def login_user(self, user) -> UserLoginResponse:
        logger.info(f"\n______________ Logging in user: {user.email} ______________")
        db_user = await self.db.users.find_one({
            "email": user.email
        })

        if not db_user:
            logger.warning(f"\n______________ Invalid login attempt for email: {user.email} ______________")
            raise HTTPException(status_code=401, detail="Invalid credentials")

        if not bcrypt.checkpw(
            user.password.encode(),
            db_user["password"].encode()
        ):
            raise HTTPException(status_code=401, detail="Invalid credentials")

        payload = {
            "user_id": str(db_user["_id"]),
            "exp": datetime.utcnow() + timedelta(days=7)  # 🔥 expiry
        }

        token = jwt.encode(
            payload,
            self.settings.JWT_SECRET,
            algorithm=self.settings.JWT_ALGORITHM
        )

        # OPTIONAL: cache token (short time only)
        await redis.set(f"user:token:{db_user['_id']}", token, 3600)
        return UserLoginResponse(
            id=str(db_user["_id"]),
            email=db_user["email"],
            username=db_user.get("username"),
            first_name=db_user.get("first_name"),
            last_name=db_user.get("last_name"),
            is_active=db_user.get("is_active"),
            access_token=token,
            token_type="bearer"
        )

    async def get_user_profile(self, user_id: str) -> Union[UserResponse, Dict[str, Any]]:
        cache_key = f"user:profile:{user_id}"

        # 🔥 check cache
        cached = await redis.get(cache_key)
        if cached:
            return json.loads(cached)

        user = await self.db.users.find_one({
            "_id": ObjectId(user_id)
        })

        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        # 🔥 cache result
        await redis.set(cache_key, json.dumps(user, default=str), 300)
        return UserResponse(
            id=str(user["_id"]),
            email=user["email"],
            username=user.get("username"),
            first_name=user.get("first_name"),
            last_name=user.get("last_name"),
            is_active=user.get("is_active")
        )

    async def get_all_users(self, user_id: str):
        try:
            if not user_id:
                raise HTTPException(status_code=403, detail="Forbidden")

            users = await self.db.users.find(
                {"_id": {"$ne": ObjectId(user_id)}}  # exclude current user
            ).to_list(length=1000)  # required for async

            # convert ObjectId to string
            for user in users:
                user["_id"] = str(user["_id"])

            return users

        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Error: {str(e)}")