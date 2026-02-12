"""Tests for configuration loading."""

import os
import tempfile
from pathlib import Path

import yaml

from dify_knowledge.config import load_config


class TestLoadConfig:
    def test_defaults_when_no_file(self) -> None:
        config = load_config("/nonexistent/path.yaml")
        assert config.api.base_url == "http://localhost/v1"
        assert config.api.api_key == ""
        assert config.chunking.max_tokens == 500

    def test_loads_from_yaml(self) -> None:
        data = {
            "api": {"base_url": "http://custom:8080/v1", "api_key": "test-key"},
            "chunking": {"max_tokens": 1000},
            "retrieval": {"top_k": 10},
        }
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            yaml.dump(data, f)
            f.flush()
            config = load_config(f.name)

        os.unlink(f.name)

        assert config.api.base_url == "http://custom:8080/v1"
        assert config.chunking.max_tokens == 1000
        assert config.retrieval.top_k == 10

    def test_env_vars_override(self, monkeypatch) -> None:  # type: ignore[no-untyped-def]
        monkeypatch.setenv("DIFY_API_KEY", "env-key-123")
        monkeypatch.setenv("DIFY_BASE_URL", "http://env-host/v1")
        config = load_config("/nonexistent/path.yaml")
        assert config.api.api_key == "env-key-123"
        assert config.api.base_url == "http://env-host/v1"
