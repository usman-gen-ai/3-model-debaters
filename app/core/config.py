from functools import lru_cache
from typing import Any, Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

MODEL_NAMES = ("debater_1", "debater_2", "debater_3", "observer", "criteria")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    # Database
    database_url: str = "postgresql+asyncpg://mindshare:mindshare@localhost:5432/mindshare"
    test_database_url: str = (
        "postgresql+asyncpg://mindshare:mindshare@localhost:5432/mindshare_test"
    )

    # Storage
    storage_backend: Literal["local", "s3"] = "local"
    local_storage_dir: str = "./data/storage"
    s3_bucket: str = ""

    # AWS
    aws_region: str = "us-east-1"
    aws_profile: str = ""

    # Bedrock model IDs (no defaults on purpose)
    debater_1_model_id: str = ""
    debater_2_model_id: str = ""
    debater_3_model_id: str = ""
    observer_model_id: str = ""
    criteria_model_id: str = ""

    # Debate controls
    max_rounds: int = 6
    consensus_a_min_score: float = 95
    consensus_a_min_voters: int = 2
    consensus_b_min_score: float = 90
    budget_limit_usd: float = 2.0
    budget_converge_hint_fraction: float = 0.75

    # Optional prices (USD per 1K tokens)
    price_debater_1_input_per_1k: float | None = None
    price_debater_1_output_per_1k: float | None = None
    price_debater_2_input_per_1k: float | None = None
    price_debater_2_output_per_1k: float | None = None
    price_debater_3_input_per_1k: float | None = None
    price_debater_3_output_per_1k: float | None = None
    price_observer_input_per_1k: float | None = None
    price_observer_output_per_1k: float | None = None
    price_criteria_input_per_1k: float | None = None
    price_criteria_output_per_1k: float | None = None

    # App
    log_level: str = "INFO"

    @property
    def effective_criteria_model_id(self) -> str:
        return self.criteria_model_id or self.observer_model_id

    def model_ids(self) -> dict[str, str]:
        """Configured model IDs by logical name (empty ones omitted)."""
        ids = {
            "debater_1": self.debater_1_model_id,
            "debater_2": self.debater_2_model_id,
            "debater_3": self.debater_3_model_id,
            "observer": self.observer_model_id,
            "criteria": self.effective_criteria_model_id,
        }
        return {k: v for k, v in ids.items() if v}

    def price_for(self, name: str) -> tuple[float, float] | None:
        """(input_per_1k, output_per_1k) for a logical model name, if both are set."""
        inp = getattr(self, f"price_{name}_input_per_1k", None)
        out = getattr(self, f"price_{name}_output_per_1k", None)
        if inp is None or out is None:
            return None
        return float(inp), float(out)

    def run_config_snapshot(self) -> dict[str, Any]:
        return {
            "max_rounds": self.max_rounds,
            "consensus_a_min_score": self.consensus_a_min_score,
            "consensus_a_min_voters": self.consensus_a_min_voters,
            "consensus_b_min_score": self.consensus_b_min_score,
            "budget_limit_usd": self.budget_limit_usd,
            "budget_converge_hint_fraction": self.budget_converge_hint_fraction,
            "models": self.model_ids(),
            "prices": {n: p for n in MODEL_NAMES if (p := self.price_for(n)) is not None},
            "storage_backend": self.storage_backend,
        }


@lru_cache
def get_settings() -> Settings:
    return Settings()
