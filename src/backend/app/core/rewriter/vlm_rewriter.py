from __future__ import annotations

import importlib.util
import json
import re
from dataclasses import dataclass
from threading import Lock

from PIL import Image


@dataclass(frozen=True)
class RewriteResult:
    positive_prompt: str
    negative_concepts: list[str]
    suggested_alpha: float


def is_vlm_rewriter_supported() -> bool:
    return (
        importlib.util.find_spec("torch") is not None
        and importlib.util.find_spec("transformers") is not None
    )


class SmartCIRRewriter:
    """Optional VLM-based query rewriter & translator (e.g. Qwen2.5-VL-3B on Kaggle cuda:1).

    Translates multilingual/Vietnamese or complex spatial CIR requests into clean English
    visual target captions + structured negative concepts, keeping zero overhead when disabled.
    """

    def __init__(
        self,
        model_name: str = "Qwen/Qwen2.5-VL-3B-Instruct",
        device: str = "cuda:1",
        enabled: bool = False,
    ) -> None:
        self._model_name = model_name
        self._device = device
        self._enabled = enabled and is_vlm_rewriter_supported()
        self._model = None
        self._processor = None
        self._lock = Lock()

    @property
    def is_available(self) -> bool:
        return self._enabled

    @property
    def model_name(self) -> str:
        return self._model_name

    def warmup(self) -> None:
        self._ensure_loaded()

    def _ensure_loaded(self) -> None:
        if self._model is not None or not self._enabled:
            return
        with self._lock:
            if self._model is not None:
                return
            import torch
            from transformers import AutoProcessor, Qwen2_5_VLForConditionalGeneration

            dtype = torch.float16 if "cuda" in self._device else torch.float32
            self._processor = AutoProcessor.from_pretrained(self._model_name)
            self._model = Qwen2_5_VLForConditionalGeneration.from_pretrained(
                self._model_name,
                torch_dtype=dtype,
                device_map=self._device,
            )
            self._model.eval()

    def rewrite(
        self,
        *,
        user_text: str,
        reference_image: Image.Image | None = None,
        default_alpha: float = 0.55,
    ) -> RewriteResult:
        if not self._enabled or not user_text.strip():
            return RewriteResult(
                positive_prompt=user_text.strip(),
                negative_concepts=[],
                suggested_alpha=default_alpha,
            )

        self._ensure_loaded()
        assert self._model is not None and self._processor is not None
        import torch

        system_prompt = (
            "You are a search query optimizer for a visual retrieval engine (SigLIP). "
            "Given a user request (possibly in Vietnamese or English) and an optional reference image, "
            "output STRICT JSON only: "
            '{"positive_prompt": "<concise visual English caption describing the target image>", '
            '"negative_concepts": ["<unwanted object/concept>"], '
            '"suggested_alpha": <float 0.15 to 0.85 for how much to keep from reference image>}.'
        )
        content: list[dict[str, object]] = []
        if reference_image is not None:
            content.append({"type": "image", "image": reference_image.convert("RGB")})
        content.append({"type": "text", "text": f"{system_prompt}\nUser request: {user_text}"})

        messages = [{"role": "user", "content": content}]
        text_input = self._processor.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True,
        )
        inputs = self._processor(
            text=[text_input],
            images=[reference_image.convert("RGB")] if reference_image is not None else None,
            padding=True,
            return_tensors="pt",
        ).to(self._device)

        with torch.inference_mode():
            generated_ids = self._model.generate(**inputs, max_new_tokens=72, do_sample=False)
            trimmed = generated_ids[:, inputs["input_ids"].shape[1] :]
            raw_out = self._processor.batch_decode(trimmed, skip_special_tokens=True)[0].strip()

        return self._parse_json_response(
            raw_out, fallback_text=user_text, default_alpha=default_alpha
        )

    @staticmethod
    def _parse_json_response(raw: str, fallback_text: str, default_alpha: float) -> RewriteResult:
        match = re.search(r"\{.*\}", raw, flags=re.DOTALL)
        if not match:
            return RewriteResult(fallback_text.strip(), [], default_alpha)
        try:
            data = json.loads(match.group(0))
            pos = str(data.get("positive_prompt") or fallback_text).strip()
            negs = [
                str(x).strip().lower() for x in data.get("negative_concepts", []) if str(x).strip()
            ]
            alpha = float(data.get("suggested_alpha", default_alpha))
            alpha = max(0.05, min(0.95, alpha))
            return RewriteResult(positive_prompt=pos, negative_concepts=negs, suggested_alpha=alpha)
        except (ValueError, TypeError):
            return RewriteResult(fallback_text.strip(), [], default_alpha)
