"""Tests for configuration module."""

import os
import tempfile
from pathlib import Path

import pytest
import yaml

from backend.config import Settings, expand_path, get_data_dir


def test_expand_path():
    """Test path expansion."""
    assert expand_path("~/test").is_absolute()
    assert expand_path("$HOME/test").is_absolute()
    assert expand_path("/absolute/path") == Path("/absolute/path")


def test_settings_default():
    """Test default settings."""
    settings = Settings()
    assert settings.app.data_dir == "~/.storywriter"
    assert settings.llm.default_backend == "ollama"
    assert settings.image.default_provider == "automatic1111"


def test_settings_from_yaml(tmp_path):
    """Test loading settings from YAML."""
    config = {
        "app": {"data_dir": "/custom/path", "log_level": "DEBUG"},
        "llm": {"default_backend": "lm_studio"},
    }
    config_file = tmp_path / "test.yaml"
    config_file.write_text(yaml.dump(config))

    # This would require modifying the config loader to accept custom path
    # For now just test the model validation
    settings = Settings(**config)
    assert settings.app.data_dir == "/custom/path"
    assert settings.app.log_level == "DEBUG"
    assert settings.llm.default_backend == "lm_studio"


def test_get_data_dir_creates_dirs(tmp_path, monkeypatch):
    """Test data directory creation."""
    test_dir = tmp_path / "test_data"
    monkeypatch.setenv("STORYWRITER_APP__DATA_DIR", str(test_dir))
    
    # Re-import to pick up new env var
    import importlib
    import backend.config
    importlib.reload(backend.config)
    
    data_dir = backend.config.get_data_dir()
    assert data_dir == test_dir
    assert (data_dir / "stories").exists()
    assert (data_dir / "images").exists()
    assert (data_dir / "cache").exists()