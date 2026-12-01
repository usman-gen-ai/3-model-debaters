from pathlib import Path

import pytest

from app.storage.local import LocalFileStorage


async def test_local_storage_roundtrip(tmp_path: Path) -> None:
    store = LocalFileStorage(tmp_path)
    assert not await store.exists("runs/1/a.txt")
    await store.put_text("runs/1/a.txt", "hello")
    assert await store.exists("runs/1/a.txt")
    assert await store.get_text("runs/1/a.txt") == "hello"
    await store.put_json("runs/1/b.json", {"x": 1})
    assert await store.get_json("runs/1/b.json") == {"x": 1}


async def test_local_storage_rejects_path_traversal(tmp_path: Path) -> None:
    store = LocalFileStorage(tmp_path)
    with pytest.raises(ValueError):
        await store.put_text("../evil.txt", "x")
