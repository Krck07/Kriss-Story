"""Configuration management for StoryWriter backend."""

import os
from pathlib import Path
from typing import Any, Dict, Optional
from functools import lru_cache

import yaml
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class BackendConfig(BaseModel):
    """LLM backend configuration."""
    base_url: str = ""
    api_key: str = ""
    timeout: int = 120
    default_model: str = ""


class ImageProviderConfig(BaseModel):
    """Image generation provider configuration."""
    base_url: str = ""
    default_model: str = ""
    workflow_file: str = ""
    model_path: str = ""
    device: str = "cuda"
    timeout: int = 300


class LLMConfig(BaseModel):
    """LLM service configuration."""
    default_backend: str = "ollama"
    backends: Dict[str, BackendConfig] = Field(default_factory=dict)


class ImageConfig(BaseModel):
    """Image generation configuration."""
    default_provider: str = "automatic1111"
    providers: Dict[str, ImageProviderConfig] = Field(default_factory=dict)


class WizardConfig(BaseModel):
    """Story wizard configuration."""
    default_genre: str = "fantasy"
    llm_model_for_wizard: str = "llama3.1:8b"


class MemoryConfig(BaseModel):
    """Memory system configuration."""
    vector_store: str = "chromadb"
    chromadb_path: str = "~/.storywriter/chromadb"
    embedding_model: str = "nomic-embed-text"
    max_memories_per_recall: int = 10
    importance_threshold: float = 0.3


class AppConfig(BaseModel):
    """Application configuration."""
    data_dir: str = "~/.storywriter"
    log_level: str = "INFO"
    auto_save_interval: int = 30
    max_context_tokens: int = 8192


class Settings(BaseSettings):
    """Main settings class combining all configs."""
    model_config = SettingsConfigDict(
        env_prefix="STORYWRITER_",
        env_nested_delimiter="__",
        extra="ignore",
        env_file=".env",
        env_file_encoding="utf-8",
    )

    app: AppConfig = Field(default_factory=AppConfig)
    llm: LLMConfig = Field(default_factory=LLMConfig)
    image: ImageConfig = Field(default_factory=ImageConfig)
    wizard: WizardConfig = Field(default_factory=WizardConfig)
    memory: MemoryConfig = Field(default_factory=MemoryConfig)


def expand_path(path: str) -> Path:
    """Expand user home directory and environment variables."""
    return Path(os.path.expandvars(os.path.expanduser(path))).resolve()


@lru_cache
def get_settings() -> Settings:
    """Load settings from YAML files with environment variable overrides."""
    # Default config path - anchored to project root (backend/../config)
    config_dir = Path(__file__).resolve().parent.parent / "config"
    default_path = config_dir / "default.yaml"
    user_path = config_dir / "user.yaml"

    # Load default config
    config_data: Dict[str, Any] = {}
    if default_path.exists():
        with open(default_path, "r", encoding="utf-8") as f:
            config_data = yaml.safe_load(f) or {}

    # Override with user config
    if user_path.exists():
        with open(user_path, "r", encoding="utf-8") as f:
            user_data = yaml.safe_load(f) or {}
            _deep_merge(config_data, user_data)

    # Expand paths in config
    if "app" in config_data and "data_dir" in config_data["app"]:
        config_data["app"]["data_dir"] = str(expand_path(config_data["app"]["data_dir"]))

    if "memory" in config_data and "chromadb_path" in config_data["memory"]:
        config_data["memory"]["chromadb_path"] = str(expand_path(config_data["memory"]["chromadb_path"]))

    if "image" in config_data and "providers" in config_data["image"]:
        for provider in config_data["image"]["providers"].values():
            if "model_path" in provider:
                provider["model_path"] = str(expand_path(provider["model_path"]))
            if "workflow_file" in provider:
                provider["workflow_file"] = str(expand_path(provider["workflow_file"]))

    return Settings(**config_data)


def _deep_merge(base: Dict[str, Any], override: Dict[str, Any]) -> None:
    """Recursively merge override dict into base dict."""
    for key, value in override.items():
        if key in base and isinstance(base[key], dict) and isinstance(value, dict):
            _deep_merge(base[key], value)
        else:
            base[key] = value


def get_data_dir() -> Path:
    """Get the application data directory, creating it if needed."""
    settings = get_settings()
    data_dir = expand_path(settings.app.data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "stories").mkdir(exist_ok=True)
    (data_dir / "images").mkdir(exist_ok=True)
    (data_dir / "cache").mkdir(exist_ok=True)
    return data_dir


def get_chromadb_path() -> Path:
    """Get the ChromaDB path, creating it if needed."""
    settings = get_settings()
    db_path = expand_path(settings.memory.chromadb_path)
    db_path.mkdir(parents=True, exist_ok=True)
    return db_path