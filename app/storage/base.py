import json
from abc import ABC, abstractmethod
from typing import Any


class StorageService(ABC):
    @abstractmethod
    async def put_text(self, key: str, text: str) -> None: ...

    @abstractmethod
    async def get_text(self, key: str) -> str: ...

    @abstractmethod
    async def exists(self, key: str) -> bool: ...

    async def put_json(self, key: str, data: Any) -> None:
        await self.put_text(key, json.dumps(data, ensure_ascii=False, default=str))

    async def get_json(self, key: str) -> Any:
        return json.loads(await self.get_text(key))
