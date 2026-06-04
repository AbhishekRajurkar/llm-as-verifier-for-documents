"""Shared configuration loaded from environment / .env file."""

import os
from pathlib import Path

from dotenv import load_dotenv

_MAV_AGENT_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _MAV_AGENT_DIR.parent
load_dotenv(_REPO_ROOT / ".env")


def _require(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(
            f"Missing required environment variable {name!r}. "
            f"Copy .env.example to .env and set it."
        )
    return value


WORKSPACE_DIR = _require("WORKSPACE_DIR")
VLLM_BASE_URL = _require("VLLM_BASE_URL")
VLLM_MODEL = os.environ.get("VLLM_MODEL", "Qwen/Qwen2.5-Coder-32B-Instruct-AWQ")
VLLM_API_KEY = os.environ.get("VLLM_API_KEY", "empty")

REPO_DIR = os.path.join(WORKSPACE_DIR, "repo")
VENV_DIR = os.path.join(WORKSPACE_DIR, "mav-env")
