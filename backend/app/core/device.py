from __future__ import annotations


def resolve_compute_device(preferred: str = "auto") -> str:
    """Resolve best available PyTorch compute device ('cuda', 'cuda:0', 'mps', 'cpu')."""
    if preferred == "cpu":
        return "cpu"

    try:
        import torch
    except ImportError:
        return "cpu"

    if preferred.startswith("cuda"):
        if torch.cuda.is_available():
            if ":" in preferred:
                idx = int(preferred.split(":", 1)[1])
                if idx < torch.cuda.device_count():
                    return preferred
            return "cuda:0"
        return "cpu"

    if preferred == "auto":
        if torch.cuda.is_available():
            return "cuda:0"
        if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
            return "mps"
        return "cpu"

    if preferred == "mps":
        if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
            return "mps"
        return "cpu"

    return "cpu"


def release_device_cache(device: str) -> None:
    """Release cached allocator blocks during batch indexing."""
    try:
        import torch

        if device == "mps" and hasattr(torch, "mps") and hasattr(torch.mps, "empty_cache"):
            torch.mps.empty_cache()
        elif device.startswith("cuda") and torch.cuda.is_available():
            torch.cuda.empty_cache()
    except ImportError:
        return
