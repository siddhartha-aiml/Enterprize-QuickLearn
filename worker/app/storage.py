from abc import ABC, abstractmethod
from pathlib import Path

import boto3
from botocore.config import Config

from app.config import settings


class MediaStorage(ABC):
    @abstractmethod
    def upload_png(self, key: str, data: bytes) -> str:
        """Persist PNG bytes at `key` (e.g. posts/<id>/slide_1.png) and return public URL."""


class LocalMediaStorage(MediaStorage):
    def __init__(self, base_dir: str, public_prefix: str) -> None:
        self.base_dir = Path(base_dir)
        self.public_prefix = public_prefix.rstrip("/")

    def upload_png(self, key: str, data: bytes) -> str:
        clean_key = key.lstrip("/")
        target = self.base_dir / clean_key
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return f"{self.public_prefix}/{clean_key}"


class R2MediaStorage(MediaStorage):
    def __init__(self) -> None:
        endpoint = f"https://{settings.r2_account_id}.r2.cloudflarestorage.com"
        self.bucket = settings.r2_bucket_name
        self.public_url = settings.r2_public_url.rstrip("/")
        self.client = boto3.client(
            "s3",
            endpoint_url=endpoint,
            aws_access_key_id=settings.r2_access_key_id,
            aws_secret_access_key=settings.r2_secret_access_key,
            config=Config(signature_version="s3v4"),
            region_name="auto",
        )

    def upload_png(self, key: str, data: bytes) -> str:
        clean_key = key.lstrip("/")
        self.client.put_object(
            Bucket=self.bucket,
            Key=clean_key,
            Body=data,
            ContentType="image/png",
            CacheControl="public, max-age=31536000, immutable",
        )
        return f"{self.public_url}/{clean_key}"


def get_media_storage() -> MediaStorage:
    if (
        settings.storage_backend.lower() == "r2"
        and settings.r2_account_id
        and settings.r2_access_key_id
        and settings.r2_secret_access_key
        and settings.r2_public_url
    ):
        return R2MediaStorage()
    return LocalMediaStorage(settings.local_media_dir, settings.local_media_public_prefix)
