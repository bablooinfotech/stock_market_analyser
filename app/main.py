from fastapi import FastAPI
from app.core.redis import redis
from app.core.config import setup_cors
from app.routes import media, users, chat, chat_socket
# from app.routes import users
from app.core.exception_handler import global_exception_handler
# from app.routes import chat, chat_socket
app = FastAPI()

setup_cors(app)

app.include_router(media.router)
app.include_router(users.router)
app.include_router(chat.router)
app.include_router(chat_socket.router)

app.add_exception_handler(Exception, global_exception_handler)

@app.on_event("startup")
async def startup():
    await redis.init()