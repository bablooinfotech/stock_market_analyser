    
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # MongoDB
    MONGO_URL: str = "mongodb+srv://babloo:Mongo%40123@youdata.dmvwzxr.mongodb.net/?appName=youdata"
    DB_NAME: str
    REDIS_URL:str = "redis://redis:6379/0"
    # JWT
    JWT_SECRET: str
    JWT_ALGORITHM: str

    # AWS
    AWS_ACCESS_KEY: str
    AWS_SECRET_KEY: str
    AWS_BUCKET_NAME: str
    AWS_REGION: str
    CLOUDFRONT_URL: str = "https://d3rj9v1la82bx0.cloudfront.net"
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


# 👇 instance (important)
settings = Settings()