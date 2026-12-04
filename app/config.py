"""Application settings. Every value can be overridden with an environment variable."""
import os
from dataclasses import dataclass, field
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


@dataclass
class Settings:
    docs_dir: Path = field(default_factory=lambda: Path(os.getenv("DOCS_DIR", BASE_DIR / "data" / "docs")))
    db_path: Path = field(default_factory=lambda: Path(os.getenv("DB_PATH", BASE_DIR / "data" / "hub.db")))
    admin_token: str = field(default_factory=lambda: os.getenv("ADMIN_TOKEN", "dev-admin-token"))
    # Minimum fused retrieval score for the system to answer (otherwise it says "I do not know").
    min_confidence: float = field(default_factory=lambda: float(os.getenv("MIN_CONFIDENCE", "0.50")))
    top_k: int = field(default_factory=lambda: int(os.getenv("TOP_K", "5")))
    # Questions per minute allowed from one IP address (protects the free LLM quota on a public deployment).
    rate_limit_per_min: int = field(default_factory=lambda: int(os.getenv("RATE_LIMIT_PER_MIN", "20")))
    # Optional generative answers. Without a key the system uses the extractive answer builder.
    # Google Gemini (free tier) is preferred when GEMINI_API_KEY is set; Anthropic Claude is the alternative.
    gemini_api_key: str | None = field(default_factory=lambda: os.getenv("GEMINI_API_KEY"))
    anthropic_api_key: str | None = field(default_factory=lambda: os.getenv("ANTHROPIC_API_KEY"))
    llm_model: str | None = field(default_factory=lambda: os.getenv("LLM_MODEL"))

    @property
    def llm_provider(self) -> str | None:
        if self.gemini_api_key:
            return "gemini"
        if self.anthropic_api_key:
            return "anthropic"
        return None

    @property
    def llm_model_name(self) -> str:
        if self.llm_model:
            return self.llm_model
        return "gemini-2.5-flash-lite" if self.llm_provider == "gemini" else "claude-sonnet-5-5"
