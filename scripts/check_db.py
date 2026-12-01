"""Connectivity check: python scripts/check_db.py"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.config import get_settings


async def main() -> int:
    settings = get_settings()
    ok = True
    for label, url in (
        ("DATABASE_URL", settings.database_url),
        ("TEST_DATABASE_URL", settings.test_database_url),
    ):
        engine = create_async_engine(url)
        try:
            async with engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
            print(f"OK   {label}")
        except Exception as exc:
            ok = False
            print(f"FAIL {label}: {exc}")
        finally:
            await engine.dispose()
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
