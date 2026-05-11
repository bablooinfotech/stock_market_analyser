from fastapi import APIRouter, Depends
from app.models.user import UserCreate, UserLogin, UserResponse, UserLoginResponse
from app.services.user_service import UserService
from app.middlewares.auth import get_current_user
from typing import List, Union, Dict, Any

router = APIRouter(prefix="/users", tags=["Users"])

user_service = UserService()

@router.post("/register")
async def register(user: UserCreate) -> UserResponse:
    return await user_service.create_user(user)

@router.post("/login")
async def login(user: UserLogin) -> UserLoginResponse:
    return await user_service.login_user(user)

@router.get("/me")
async def get_current_user_profile(current_user=Depends(get_current_user)) -> Union[UserResponse, Dict[str, Any]]:
    return await user_service.get_user_profile(current_user["id"])


@router.get("/all")
async def get_all_users(current_user = Depends(get_current_user)):
    return await user_service.get_all_users(current_user["id"])