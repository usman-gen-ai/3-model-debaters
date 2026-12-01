import asyncio
from pathlib import Path

from app.storage.base import StorageService


class LocalFileStorage(StorageService):
    def __init__(self, base_dir: str | Path) -> None:
        self._base = Path(base_dir).resolve()

    def _path(self, key: str) -> Path:
        path = (self._base / key.lstrip("/")).resolve()
        if not path.is_relative_to(self._base):
            raise ValueError(f"Invalid storage key: {key!r}")
        return path

    async def put_text(self, key: str, text: str) -> None:
        path = self._path(key)

        def _write() -> None:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")

        await asyncio.to_thread(_write)

    async def get_text(self, key: str) -> str:
        path = self._path(key)
        return await asyncio.to_thread(path.read_text, encoding="utf-8")

    async def exists(self, key: str) -> bool:
        path = self._path(key)
        return await asyncio.to_thread(path.is_file)
