"""Object storage (MinIO / S3). Nothing here touches the network at import time."""

from collections.abc import Iterator
from functools import lru_cache
from typing import BinaryIO

from minio import Minio
from minio.error import S3Error

from app.core.config import settings


class ObjectStorage:
    def __init__(self) -> None:
        self._client = Minio(
            endpoint=settings.MINIO_ENDPOINT,
            access_key=settings.MINIO_ACCESS_KEY,
            secret_key=settings.MINIO_SECRET_KEY,
            secure=settings.MINIO_SECURE,
        )
        self._bucket = settings.MINIO_BUCKET
        self._bucket_ready = False

    def ensure_bucket(self) -> None:
        if self._bucket_ready:
            return
        if not self._client.bucket_exists(bucket_name=self._bucket):
            try:
                self._client.make_bucket(bucket_name=self._bucket)
            except S3Error as err:
                # Another process created it between the check and the call.
                if err.code not in {"BucketAlreadyOwnedByYou", "BucketAlreadyExists"}:
                    raise
        self._bucket_ready = True

    def put(self, name: str, data: BinaryIO, size: int, content_type: str) -> None:
        self.ensure_bucket()
        self._client.put_object(
            bucket_name=self._bucket,
            object_name=name,
            data=data,
            length=size,
            content_type=content_type,
        )

    def stream(self, name: str, chunk_size: int = 64 * 1024) -> Iterator[bytes]:
        response = self._client.get_object(bucket_name=self._bucket, object_name=name)
        try:
            yield from response.stream(chunk_size)
        finally:
            response.close()
            response.release_conn()

    def exists(self, name: str) -> bool:
        try:
            self._client.stat_object(bucket_name=self._bucket, object_name=name)
            return True
        except S3Error as err:
            if err.code in {"NoSuchKey", "NoSuchBucket", "NoSuchObject"}:
                return False
            raise

    def delete(self, name: str) -> None:
        self._client.remove_object(bucket_name=self._bucket, object_name=name)

    def ping(self) -> None:
        self._client.bucket_exists(bucket_name=self._bucket)


@lru_cache
def get_storage() -> ObjectStorage:
    return ObjectStorage()
