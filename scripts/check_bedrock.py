"""Bedrock smoke test: python scripts/check_bedrock.py

Calls each configured model ID once via bedrock-runtime `converse` and prints OK/FAIL.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import boto3

from app.core.config import get_settings


def main() -> int:
    settings = get_settings()
    models = settings.model_ids()
    if not models:
        print("FAIL no model IDs configured (set DEBATER_*_MODEL_ID / OBSERVER_MODEL_ID in .env)")
        return 1

    session = boto3.Session(
        profile_name=settings.aws_profile or None, region_name=settings.aws_region
    )
    client = session.client("bedrock-runtime")

    failures = 0
    for name, model_id in models.items():
        try:
            resp = client.converse(
                modelId=model_id,
                messages=[{"role": "user", "content": [{"text": "Reply with the word: OK"}]}],
                inferenceConfig={"maxTokens": 16, "temperature": 0},
            )
            usage = resp.get("usage", {})
            print(
                f"OK   {name} ({model_id}) "
                f"in={usage.get('inputTokens')} out={usage.get('outputTokens')}"
            )
        except Exception as exc:
            failures += 1
            print(f"FAIL {name} ({model_id}): {exc}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
