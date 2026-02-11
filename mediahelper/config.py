"""Configuration management for mediahelper."""

import json
import os
from pathlib import Path


MEDIAHELPER_DIR = Path.home() / ".mediahelper"
CONFIG_PATH = MEDIAHELPER_DIR / "config.json"
VENV_DIR = MEDIAHELPER_DIR / "venv"

DEFAULT_CONFIG = {
    "model": "mistral",
    "ollama_host": "http://localhost:11434",
}


def load_config() -> dict:
    """Load config from ~/.mediahelper/config.json, creating defaults if needed."""
    MEDIAHELPER_DIR.mkdir(parents=True, exist_ok=True)

    if CONFIG_PATH.exists():
        try:
            with open(CONFIG_PATH) as f:
                user_config = json.load(f)
            config = {**DEFAULT_CONFIG, **user_config}
        except (json.JSONDecodeError, ValueError):
            config = DEFAULT_CONFIG.copy()
    else:
        config = DEFAULT_CONFIG.copy()
        save_config(config)

    # Environment variable override for model
    env_model = os.environ.get("MEDIAHELPER_MODEL")
    if env_model:
        config["model"] = env_model

    return config


def save_config(config: dict) -> None:
    """Save config to ~/.mediahelper/config.json."""
    MEDIAHELPER_DIR.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_PATH, "w") as f:
        json.dump(config, f, indent=2)
        f.write("\n")
