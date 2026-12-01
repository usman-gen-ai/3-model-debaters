from app.core.config import Settings
from app.storage.base import StorageService
from app.storage.local import LocalFileStorage


def get_storage(settings: Settings) -> StorageService:
    """Select storage by STORAGE_BACKEND; 'local' is the default for AWS-free dev."""
    if settings.storage_backend == "s3":
        if not settings.s3_bucket:
            raise RuntimeError("STORAGE_BACKEND=s3 requires S3_BUCKET to be set")
        from app.storage.s3 import S3Storage

        return S3Storage(
            bucket=settings.s3_bucket,
            region=settings.aws_region,
            profile=settings.aws_profile or None,
        )
    return LocalFileStorage(settings.local_storage_dir)
