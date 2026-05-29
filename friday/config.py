"""
FRIDAY Configuration -- Pydantic Settings loaded from .env file.

Supports: Groq (free), Anthropic, OpenAI as primary LLM providers.
Multi-AI consensus with Google Gemini, DeepSeek, and more.
IoT via Home Assistant, Tuya, MQTT.
"""

from __future__ import annotations

import os
from dotenv import load_dotenv
from enum import Enum
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings


# -- Resolve project root ------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Load environment variables into os.environ for third-party libraries (litellm, cartesia, etc.)
load_dotenv(PROJECT_ROOT / ".env")

DATA_DIR = PROJECT_ROOT / "data"
VOICEPRINT_DIR = DATA_DIR / "voiceprints"
CHECKPOINT_DIR = DATA_DIR / "checkpoints"
LOG_DIR = DATA_DIR / "logs"

# Ensure runtime directories exist
for _dir in (DATA_DIR, VOICEPRINT_DIR, CHECKPOINT_DIR, LOG_DIR):
    _dir.mkdir(parents=True, exist_ok=True)


class SafetyMode(str, Enum):
    STRICT = "strict"
    MODERATE = "moderate"
    PERMISSIVE = "permissive"


class Settings(BaseSettings):
    """Central configuration for FRIDAY."""

    # -- Primary LLM Provider ------------------------------------------
    llm_provider: Literal["anthropic", "openai", "groq", "google", "ollama"] = Field(
        default="google", alias="FRIDAY_LLM_PROVIDER",
    )
    anthropic_api_key: str = Field(default="", alias="ANTHROPIC_API_KEY")
    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    groq_api_key: str = Field(default="", alias="GROQ_API_KEY")
    llm_model: str = Field(default="", description="Override the default model name.")
    ollama_url: str = Field(default="http://localhost:11434", alias="FRIDAY_OLLAMA_URL")

    # -- Multi-AI Keys ---------------------------------------------------
    google_api_key: str = Field(default="", alias="GOOGLE_API_KEY")
    gemini_api_key: str = Field(default="", alias="GEMINI_API_KEY")
    deepseek_api_key: str = Field(default="", alias="DEEPSEEK_API_KEY")
    together_api_key: str = Field(default="", alias="TOGETHER_API_KEY")
    multi_ai_enabled: bool = Field(default=True, alias="FRIDAY_MULTI_AI")

    # -- Cartesia TTS ----------------------------------------------------
    cartesia_api_key: str = Field(default="", alias="CARTESIA_API_KEY")
    voice_id: str = Field(
        default="a0e99841-438c-4a64-b679-ae501e7d6091", alias="FRIDAY_VOICE_ID",
    )

    # -- Hugging Face ----------------------------------------------------
    hf_token: str = Field(default="", alias="HF_TOKEN")

    # -- Whisper STT -----------------------------------------------------
    whisper_model: str = Field(default="base", alias="FRIDAY_WHISPER_MODEL")
    device: str = Field(default="auto", alias="FRIDAY_DEVICE")
    mic_device: int = Field(default=-1, alias="FRIDAY_MIC_DEVICE")  # -1 = auto-detect

    # -- Safety ----------------------------------------------------------
    safety_mode: SafetyMode = Field(default=SafetyMode.MODERATE, alias="FRIDAY_SAFETY_MODE")

    # -- Voice Auth ------------------------------------------------------
    auth_threshold: float = Field(default=0.25, alias="FRIDAY_AUTH_THRESHOLD")

    # -- IoT / Smart Home ------------------------------------------------
    ha_url: str = Field(default="", alias="FRIDAY_HA_URL")
    ha_token: str = Field(default="", alias="FRIDAY_HA_TOKEN")
    mqtt_broker: str = Field(default="", alias="FRIDAY_MQTT_BROKER")
    mqtt_port: int = Field(default=1883, alias="FRIDAY_MQTT_PORT")

    # -- Misc ------------------------------------------------------------
    log_level: str = Field(default="INFO", alias="FRIDAY_LOG_LEVEL")
    max_execution_time: int = Field(default=300, alias="FRIDAY_MAX_EXECUTION_TIME")

    model_config = {
        "env_file": str(PROJECT_ROOT / ".env"),
        "env_file_encoding": "utf-8",
        "extra": "ignore",
        "populate_by_name": True,
    }

    @field_validator("device")
    @classmethod
    def resolve_device(cls, v: str) -> str:
        if v == "auto":
            try:
                import torch
                return "cuda" if torch.cuda.is_available() else "cpu"
            except ImportError:
                return "cpu"
        return v

    @property
    def resolved_llm_model(self) -> str:
        if self.llm_model:
            return self.llm_model
        if self.llm_provider == "anthropic":
            return "claude-sonnet-4-20250514"
        if self.llm_provider == "groq":
            return "llama-3.3-70b-versatile"
        if self.llm_provider == "google":
            return "gemini-2.0-flash"
        if self.llm_provider == "ollama":
            return "qwen2.5-coder:7b"
        return "gpt-4o"

    @property
    def resolved_google_api_key(self) -> str:
        return self.google_api_key or self.gemini_api_key

    @property
    def has_cartesia(self) -> bool:
        return bool(self.cartesia_api_key and not self.cartesia_api_key.startswith("your-"))

    @property
    def has_llm_key(self) -> bool:
        if self.llm_provider == "ollama":
            return True
        if self.llm_provider == "anthropic":
            return bool(self.anthropic_api_key and not self.anthropic_api_key.startswith("your-"))
        if self.llm_provider == "groq":
            return bool(self.groq_api_key and not self.groq_api_key.startswith("your-"))
        if self.llm_provider == "google":
            return bool(self.resolved_google_api_key and not self.resolved_google_api_key.startswith("your-"))
        return bool(self.openai_api_key and not self.openai_api_key.startswith("your-"))

    @property
    def has_home_assistant(self) -> bool:
        return bool(self.ha_url and self.ha_token)

    @property
    def has_mqtt(self) -> bool:
        return bool(self.mqtt_broker)

    @property
    def multi_ai_count(self) -> int:
        count = 0
        if self.anthropic_api_key and not self.anthropic_api_key.startswith("your-"):
            count += 1
        if self.openai_api_key and not self.openai_api_key.startswith("your-"):
            count += 1
        if self.google_api_key and not self.google_api_key.startswith("your-"):
            count += 1
        if self.deepseek_api_key and not self.deepseek_api_key.startswith("your-"):
            count += 1
        if self.groq_api_key and not self.groq_api_key.startswith("your-"):
            count += 2  # Groq provides both Llama and Mixtral
        return count


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
