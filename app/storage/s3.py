import asyncio
from typing import Any

import boto3
from botocore.exceptions import ClientError

from app.storage.base import StorageService


class S3Storage(StorageService):
    def __init__(self, bucket: str, region: str | None = None, profile: str | None = None) -> None:
        session = boto3.Session(profile_name=profile or None, region_name=region or None)
        self._client: Any = session.client("s3")
        self._bucket = bucket

    async def put_text(self, key: str, text: str) -> None:
        await asyncio.to_thread(
            self._client.put_object,
            Bucket=self._bucket,
            Key=key,
            Body=text.encode("utf-8"),
            ContentType="text/plain; charset=utf-8",
        )

    async def get_text(self, key: str) -> str:
        def _get() -> str:
            obj = self._client.get_object(Bucket=self._bucket, Key=key)
            return obj["Body"].read().decode("utf-8")

        return await asyncio.to_thread(_get)

    async def exists(self, key: str) -> bool:
        def _head() -> bool:
            try:
                self._client.head_object(Bucket=self._bucket, Key=key)
            except ClientError as exc:
                if exc.response.get("Error", {}).get("Code") in {"404", "NoSuchKey", "NotFound"}:
                    return False
                raise
            return True

        return await asyncio.to_thread(_head)
