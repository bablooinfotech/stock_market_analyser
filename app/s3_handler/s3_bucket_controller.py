import boto3
import uuid
from app.config import settings


class S3Service:
    def __init__(self):
        self.settings = settings
        self.s3 = boto3.client(
            "s3",
            aws_access_key_id=settings.AWS_ACCESS_KEY,
            aws_secret_access_key=settings.AWS_SECRET_KEY,
            region_name=settings.AWS_REGION
        )

    def upload_file(self, file, filename, media_type):
        key = f"media/{media_type}/{uuid.uuid4()}_{filename}"

        self.s3.upload_fileobj(
            file,
            self.settings.AWS_BUCKET_NAME,
            key,
            ExtraArgs={
                "CacheControl": "max-age=31536000"  # 🔥 1 year cache
            }
        )
        return key

    def delete_file(self, key):
        self.s3.delete_object(
            Bucket=self.settings.AWS_BUCKET_NAME,
            Key=key
        )

    def delete_multiple(self, keys: list):
        if not keys:
            return

        objects = [{"Key": key} for key in keys]

        self.s3.delete_objects(
            Bucket=self.settings.AWS_BUCKET_NAME,
            Delete={"Objects": objects}
        )

