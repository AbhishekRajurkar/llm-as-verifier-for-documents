import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from config import VLLM_API_KEY, VLLM_BASE_URL, VLLM_MODEL  # noqa: E402

__all__ = ["VLLM_API_KEY", "VLLM_BASE_URL", "VLLM_MODEL"]
