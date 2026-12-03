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
    # Optional generative answers. Without a key the system uses the extractive answer builder.
    anthropic_api_key: str | None = field(default_factory=lambda: os.getenv("ANTHROPIC_API_KEY"))
    llm_model: str = field(default_factory=lambda: os.getenv("LLM_MODEL", "claude-sonnet-5-5"))
