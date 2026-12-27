from __future__ import annotations

from typing import Literal


def resolve_compute_device(preferred: Literal["auto", "mps", "cuda", "cpu"] = "auto") -> str:
    """Resolve best available PyTorch compute device with safe fallback on Apple Silicon."""
    if preferred == "cpu":
        return "cpu"

    try:
        import torch
    except ImportError:
        return "cpu"

    if preferred in ("auto", "mps"):
        if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
            return "mps"
        if preferred == "mps":
            return "cpu"

    if preferred in ("auto", "cuda"):
        if torch.cuda.is_available():
            return "cuda"

    return "cpu"


def release_device_cache(device: str) -> None:
    """Release cached allocator blocks during batch indexing on 8GB Unified Memory Macs."""
    try:
        import torch

        if device == "mps" and hasattr(torch, "mps") and hasattr(torch.mps, "empty_cache"):
            torch.mps.empty_cache()
        elif device == "cuda" and torch.cuda.is_available():
            torch.cuda.empty_cache()
    except ImportError:
        return
