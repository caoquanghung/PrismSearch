#!/usr/bin/env python3
"""Automated Playwright Demo Video Recorder for PrismSearch (CS419 — 24125010).

Covers all 5 scenes from docs/DEMO_SCRIPT.md against the live 25,000-image Kaggle backend,
injecting a clean cursor ripple & scene caption banner, verifying every image loads cleanly,
and transcoding the output to H.264 MP4 at demo/PrismSearch_demo.mp4.
"""

from __future__ import annotations

import math
import subprocess
import tempfile
import time
from pathlib import Path

import httpx
import imageio_ffmpeg
from playwright.sync_api import Page, sync_playwright

PROJECT_ROOT = Path(__file__).resolve().parents[1]
FRONTEND_URL = "http://127.0.0.1:5173"
TUNNEL_URL = "https://manitoba-logging-pools-harold.trycloudflare.com"
SAMPLE_DIR = PROJECT_ROOT / "demo" / "sample_queries"
OUTPUT_MP4 = PROJECT_ROOT / "demo" / "PrismSearch_demo.mp4"

VIEWPORT = {"width": 1440, "height": 900}

OVERLAY_INIT_JS = """
window.addEventListener('DOMContentLoaded', () => {
  // Subtle glowing cursor indicator
  const cursor = document.createElement('div');
  cursor.id = '__demo_cursor';
  Object.assign(cursor.style, {
    position: 'fixed',
    top: '-40px',
    left: '-40px',
    width: '20px',
    height: '20px',
    borderRadius: '9999px',
    border: '2.5px solid #818cf8',
    backgroundColor: 'rgba(99, 102, 241, 0.25)',
    boxShadow: '0 0 12px rgba(99, 102, 241, 0.7)',
    pointerEvents: 'none',
    zIndex: '999999',
    transform: 'translate(-50%, -50%)',
    transition: 'transform 0.08s ease-out, background-color 0.12s',
  });
  document.body.appendChild(cursor);

  document.addEventListener('mousemove', (e) => {
    cursor.style.left = e.clientX + 'px';
    cursor.style.top = e.clientY + 'px';
  }, true);

  document.addEventListener('mousedown', () => {
    cursor.style.transform = 'translate(-50%, -50%) scale(0.75)';
    cursor.style.backgroundColor = 'rgba(244, 63, 94, 0.45)';
  }, true);

  document.addEventListener('mouseup', () => {
    cursor.style.transform = 'translate(-50%, -50%) scale(1)';
    cursor.style.backgroundColor = 'rgba(99, 102, 241, 0.25)';
  }, true);

  // Clean bottom-center scene subtitle banner
  const banner = document.createElement('div');
  banner.id = '__demo_banner';
  Object.assign(banner.style, {
    position: 'fixed',
    bottom: '20px',
    left: '50%',
    transform: 'translateX(-50%)',
    padding: '10px 22px',
    borderRadius: '9999px',
    backgroundColor: 'rgba(15, 23, 42, 0.92)',
    border: '1px solid rgba(129, 140, 248, 0.45)',
    boxShadow: '0 10px 30px rgba(0, 0, 0, 0.55)',
    color: '#f8fafc',
    fontSize: '14px',
    fontWeight: '600',
    letterSpacing: '0.01em',
    backdropFilter: 'blur(8px)',
    pointerEvents: 'none',
    zIndex: '999998',
    maxWidth: '82vw',
    textAlign: 'center',
    transition: 'opacity 0.25s ease',
  });
  banner.textContent = 'PrismSearch — Interactive Multimodal Image Search (25,000 Flickr30k Images)';
  document.body.appendChild(banner);

  window.__setDemoCaption = (text) => {
    banner.textContent = text;
  };
});
"""


def set_caption(page: Page, text: str) -> None:
    page.evaluate("(t) => window.__setDemoCaption && window.__setDemoCaption(t)", text)


def wait_for_search_and_images(page: Page, min_imgs: int = 4, extra_ms: int = 900) -> None:
    """Wait until search button is idle and above-the-fold result thumbnails finish loading."""
    page.wait_for_function(
        """() => {
            const btn = document.querySelector('button[type="submit"]');
            return btn && !btn.disabled && !btn.textContent.includes('Searching');
        }""",
        timeout=30000,
    )
    page.wait_for_function(
        f"""() => {{
            const imgs = Array.from(document.querySelectorAll('article img')).filter(
                img => img.getBoundingClientRect().top < window.innerHeight + 40
            );
            if (imgs.length < {min_imgs}) return false;
            return imgs.every(img => img.complete && img.naturalWidth > 0);
        }}""",
        timeout=30000,
    )
    page.wait_for_timeout(extra_ms)


def smooth_click(page: Page, locator, pause_after_ms: int = 450) -> None:
    box = locator.bounding_box()
    if box:
        page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2, steps=12)
        page.wait_for_timeout(120)
    locator.click()
    page.wait_for_timeout(pause_after_ms)


def set_range_slider(page: Page, locator, value: str) -> None:
    box = locator.bounding_box()
    if box:
        page.mouse.move(box["x"] + box["width"] * 0.6, box["y"] + box["height"] / 2, steps=10)
    locator.evaluate(
        """(el, val) => {
            const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
            setter.call(el, val);
            el.dispatchEvent(new Event('input', { bubbles: true }));
            el.dispatchEvent(new Event('change', { bubbles: true }));
        }""",
        value,
    )
    page.wait_for_timeout(400)


def draw_polyline(
    page: Page, box: dict, norm_points: list[tuple[float, float]], steps_per_seg: int = 6
) -> None:
    if not norm_points:
        return
    x0 = box["x"] + norm_points[0][0] * box["width"]
    y0 = box["y"] + norm_points[0][1] * box["height"]
    page.mouse.move(x0, y0, steps=8)
    page.mouse.down()
    for nx, ny in norm_points[1:]:
        tx = box["x"] + nx * box["width"]
        ty = box["y"] + ny * box["height"]
        page.mouse.move(tx, ty, steps=steps_per_seg)
    page.mouse.up()
    page.wait_for_timeout(280)


def circle_points(
    cx: float, cy: float, rx: float, ry: float, n: int = 18
) -> list[tuple[float, float]]:
    return [
        (cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n))
        for i in range(n + 1)
    ]


def prewarm_vlm_cache() -> None:
    """Pre-warm the Vietnamese VLM CIR query once so Scene 5B runs smoothly on camera."""
    print("[prewarm] Checking tunnel health & pre-warming Vietnamese VLM cache...")
    with httpx.Client(timeout=60.0) as client:
        h = client.get(f"{TUNNEL_URL}/api/health")
        h.raise_for_status()
        print("[prewarm] Health:", h.json())
        # Pre-warm VLM for the uploaded city_street_bike.jpg data URL style (text-only fallback warm)
        r = client.post(
            f"{TUNNEL_URL}/api/search",
            json={
                "reference_image_id": "fk-19819",
                "text": "chuyển sang ban đêm có đèn neon, không có ô tô",
                "use_smart_rewriter": True,
                "top_k": 6,
            },
        )
        print(
            "[prewarm] VLM status:",
            r.status_code,
            r.json().get("diagnostics", {}).get("rewritten_prompt"),
        )


def main() -> None:
    prewarm_vlm_cache()
    OUTPUT_MP4.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="prism_video_") as tmp_dir:
        tmp_path = Path(tmp_dir)

        with sync_playwright() as p:
            browser = p.chromium.launch(
                channel="chrome",
                headless=True,
                args=["--window-size=1440,900"],
            )
            context = browser.new_context(
                viewport=VIEWPORT,
                record_video_dir=str(tmp_path),
                record_video_size=VIEWPORT,
                device_scale_factor=1,
            )
            # Pre-configure live Kaggle 25k tunnel before first paint + inject caption/cursor overlay
            context.add_init_script(
                f"window.localStorage.setItem('prism_api_base_url', {TUNNEL_URL!r});"
            )
            context.add_init_script(OVERLAY_INIT_JS)

            page = context.new_page()
            page.goto(FRONTEND_URL, wait_until="networkidle")
            wait_for_search_and_images(page, min_imgs=6, extra_ms=2200)

            # =====================================================================
            # SCENE 1: Overview, Facet Browsing (Blue + Landscape) & Load More
            # =====================================================================
            set_caption(
                page,
                "Scene 1/5 · PrismSearch (Kaggle 2×T4 · SigLIP-SO400M · 25,000 Flickr30k Images) — Facet Browsing",
            )
            page.wait_for_timeout(1800)

            smooth_click(page, page.locator('button[title="blue"]'), pause_after_ms=300)
            wait_for_search_and_images(page, min_imgs=6, extra_ms=1200)

            smooth_click(
                page, page.get_by_role("button", name="landscape", exact=True), pause_after_ms=300
            )
            wait_for_search_and_images(page, min_imgs=6, extra_ms=1400)

            set_caption(
                page, "Scene 1/5 · Instant Facet Filtering (Blue + Landscape) & Smooth Pagination"
            )
            page.evaluate("window.scrollTo({ top: 900, behavior: 'smooth' })")
            page.wait_for_timeout(900)
            load_more = page.get_by_role("button", name="Load More")
            if load_more.count() > 0:
                smooth_click(page, load_more.first, pause_after_ms=900)
                page.evaluate("window.scrollTo({ top: 1500, behavior: 'smooth' })")
                page.wait_for_timeout(1200)
            page.evaluate("window.scrollTo({ top: 0, behavior: 'smooth' })")
            page.wait_for_timeout(700)
            smooth_click(page, page.get_by_role("button", name="Reset"), pause_after_ms=300)
            wait_for_search_and_images(page, min_imgs=6, extra_ms=800)

            # =====================================================================
            # SCENE 2: Semantic Text (Hybrid DBSF) + Orthogonal Negation + MMR
            # =====================================================================
            set_caption(page, "Scene 2/5 · Hybrid Text Search (SigLIP Dense + BM25 DBSF Fusion)")
            text_input = page.locator("form input[type='text']").first
            smooth_click(page, text_input, pause_after_ms=200)
            text_input.fill("")
            text_input.type("golden sunset mountain lake", delay=40)
            smooth_click(page, page.locator("button[type='submit']"), pause_after_ms=300)
            wait_for_search_and_images(page, min_imgs=6, extra_ms=2200)

            set_caption(
                page,
                "Scene 2/5 · Linguistic Negation via Gram-Schmidt Orthogonal Rejection ('without people -crowd')",
            )
            smooth_click(page, text_input, pause_after_ms=200)
            text_input.fill("")
            text_input.type("sunny ocean beach without people -crowd", delay=38)
            smooth_click(page, page.locator("button[type='submit']"), pause_after_ms=300)
            wait_for_search_and_images(page, min_imgs=6, extra_ms=2400)

            set_caption(
                page,
                "Scene 2/5 · Result Diversity Reranking (MMR = 60%) & Engine Ablation Controls",
            )
            mmr_slider = page.locator("input[type='range'][max='0.75']")
            set_range_slider(page, mmr_slider, "0.6")
            wait_for_search_and_images(page, min_imgs=6, extra_ms=2000)

            # Briefly showcase Retrieval Engine Controls drawer
            smooth_click(
                page,
                page.get_by_role("button", name="Retrieval Engine Controls"),
                pause_after_ms=1400,
            )
            smooth_click(
                page,
                page.get_by_role("button", name="Retrieval Engine Controls"),
                pause_after_ms=400,
            )

            smooth_click(page, page.get_by_role("button", name="Reset"), pause_after_ms=300)
            wait_for_search_and_images(page, min_imgs=6, extra_ms=600)

            # =====================================================================
            # SCENE 3: Freehand Sketch (Dual-Edge SBIR) & Sketch + Text CIR
            # =====================================================================
            set_caption(
                page, "Scene 3/5 · Freehand Sketch Search (perfect-freehand + Dual Photo/Edge SBIR)"
            )
            smooth_click(
                page, page.get_by_role("button", name="Sketch", exact=True), pause_after_ms=400
            )
            canvas = page.locator("canvas")
            cbox = canvas.bounding_box()
            assert cbox is not None

            # Draw clean Bicycle silhouette (2 wheels + frame + saddle + handlebars)
            draw_polyline(page, cbox, circle_points(0.28, 0.70, 0.12, 0.16), steps_per_seg=2)
            draw_polyline(page, cbox, circle_points(0.72, 0.70, 0.12, 0.16), steps_per_seg=2)
            draw_polyline(
                page,
                cbox,
                [(0.28, 0.70), (0.48, 0.70), (0.64, 0.42), (0.38, 0.44), (0.28, 0.70)],
                steps_per_seg=4,
            )
            draw_polyline(page, cbox, [(0.38, 0.44), (0.48, 0.70)], steps_per_seg=4)
            draw_polyline(page, cbox, [(0.64, 0.42), (0.72, 0.70)], steps_per_seg=4)
            draw_polyline(page, cbox, [(0.33, 0.40), (0.44, 0.40)], steps_per_seg=3)
            draw_polyline(page, cbox, [(0.60, 0.36), (0.70, 0.36)], steps_per_seg=3)

            wait_for_search_and_images(page, min_imgs=6, extra_ms=2800)

            # Clear canvas and draw Sailboat + Text ("sunset ocean") -> Composed Sketch+Text CIR
            set_caption(
                page,
                "Scene 3/5 · Composed Sketch + Text Retrieval (Sailboat Sketch + 'sunset ocean')",
            )
            smooth_click(page, page.locator('button[title="Clear canvas"]'), pause_after_ms=300)

            # Blue waves
            smooth_click(page, page.locator('button[title="Ink #0284c7"]'), pause_after_ms=200)
            draw_polyline(
                page,
                cbox,
                [(0.08, 0.78), (0.35, 0.75), (0.65, 0.80), (0.92, 0.77)],
                steps_per_seg=4,
            )
            draw_polyline(page, cbox, [(0.14, 0.86), (0.50, 0.83), (0.86, 0.86)], steps_per_seg=4)
            # Dark hull & mast
            smooth_click(page, page.locator('button[title="Ink #0f172a"]'), pause_after_ms=200)
            draw_polyline(
                page,
                cbox,
                [(0.30, 0.62), (0.70, 0.62), (0.62, 0.74), (0.38, 0.74), (0.30, 0.62)],
                steps_per_seg=4,
            )
            draw_polyline(page, cbox, [(0.50, 0.62), (0.50, 0.18)], steps_per_seg=4)
            # Red sail
            smooth_click(page, page.locator('button[title="Ink #dc2626"]'), pause_after_ms=200)
            draw_polyline(
                page,
                cbox,
                [(0.51, 0.20), (0.72, 0.56), (0.51, 0.56), (0.51, 0.20)],
                steps_per_seg=4,
            )

            smooth_click(page, text_input, pause_after_ms=200)
            text_input.fill("")
            text_input.type("sunset ocean", delay=45)
            smooth_click(page, page.locator("button[type='submit']"), pause_after_ms=300)
            wait_for_search_and_images(page, min_imgs=6, extra_ms=2800)

            # =====================================================================
            # SCENE 4: Image Retrieval (1-Click Dataset Picker + Upload) & Lightbox
            # =====================================================================
            smooth_click(page, page.get_by_role("button", name="Reset"), pause_after_ms=300)
            wait_for_search_and_images(page, min_imgs=6, extra_ms=500)

            set_caption(
                page, "Scene 4/5 · Image-to-Image Search: 1-Click Dataset Picker (Shuffle & Search)"
            )
            smooth_click(
                page, page.get_by_role("button", name="Image", exact=True), pause_after_ms=500
            )
            shuffle_btn = page.get_by_role("button", name="Shuffle")
            if shuffle_btn.count() > 0:
                smooth_click(page, shuffle_btn, pause_after_ms=700)
                sample_tiles = page.locator("aside .grid.grid-cols-3 button")
                if sample_tiles.count() > 0:
                    smooth_click(page, sample_tiles.first, pause_after_ms=300)
                    wait_for_search_and_images(page, min_imgs=6, extra_ms=2200)

            # Clear anchor and upload real dataset image dog_beach.jpg
            set_caption(
                page, "Scene 4/5 · Reference Image Upload (dog_beach.jpg) & Lightbox Inspection"
            )
            # Clear current anchor via Reset then switch to Image
            smooth_click(page, page.get_by_role("button", name="Reset"), pause_after_ms=250)
            smooth_click(
                page, page.get_by_role("button", name="Image", exact=True), pause_after_ms=250
            )
            page.locator("input[type='file']").set_input_files(str(SAMPLE_DIR / "dog_beach.jpg"))
            page.wait_for_timeout(400)
            smooth_click(page, page.locator("button[type='submit']"), pause_after_ms=300)
            wait_for_search_and_images(page, min_imgs=6, extra_ms=2200)

            # Open Lightbox on Card #1, browse with Arrow keys, then pivot into CIR Anchor
            first_card_img = page.locator("article img").first
            smooth_click(page, first_card_img, pause_after_ms=1100)
            page.keyboard.press("ArrowRight")
            page.wait_for_timeout(1100)
            page.keyboard.press("ArrowLeft")
            page.wait_for_timeout(1000)
            smooth_click(
                page,
                page.get_by_role("button", name="Use as CIR Anchor (+ Text)"),
                pause_after_ms=450,
            )

            # =====================================================================
            # SCENE 5: Composed Image Retrieval (SLERP + Vietnamese VLM) & Feedback
            # =====================================================================
            set_caption(
                page,
                "Scene 5/5 · Composed Image Retrieval (SLERP): Beach Dog Anchor + 'running in winter snow'",
            )
            smooth_click(page, text_input, pause_after_ms=200)
            text_input.fill("")
            text_input.type("running in winter snow", delay=42)
            alpha_slider = page.locator("input[type='range'][max='0.95']")
            if alpha_slider.count() > 0:
                set_range_slider(page, alpha_slider, "0.45")
            smooth_click(page, page.locator("button[type='submit']"), pause_after_ms=300)
            wait_for_search_and_images(page, min_imgs=6, extra_ms=3200)

            # 5B: Vietnamese CIR with Qwen2.5-VL-3B Smart Rewrite!
            set_caption(
                page,
                "Scene 5/5 · Vietnamese CIR with Qwen2.5-VL-3B Smart Rewrite (Kaggle GPU cuda:1)",
            )
            smooth_click(page, page.get_by_role("button", name="Reset"), pause_after_ms=250)
            smooth_click(
                page, page.get_by_role("button", name="Image", exact=True), pause_after_ms=250
            )
            # First search city street bike so we pin catalog image fk-19819 (which hits our warm VLM cache cleanly!)
            smooth_click(page, text_input, pause_after_ms=150)
            text_input.fill("bicycle parked on city street")
            smooth_click(page, page.locator("button[type='submit']"), pause_after_ms=250)
            wait_for_search_and_images(page, min_imgs=6, extra_ms=900)

            # Click Modify on Card #1 (fk-19819) -> toggle VLM Rewrite ON -> type Vietnamese CIR prompt
            smooth_click(page, page.get_by_role("button", name="Modify").first, pause_after_ms=400)
            vlm_btn = page.get_by_role("button", name="VLM Rewrite")
            if vlm_btn.count() > 0:
                smooth_click(page, vlm_btn, pause_after_ms=300)
            smooth_click(page, text_input, pause_after_ms=150)
            text_input.fill("")
            text_input.type("chuyển sang ban đêm có đèn neon, không có ô tô", delay=40)
            smooth_click(page, page.locator("button[type='submit']"), pause_after_ms=300)
            wait_for_search_and_images(page, min_imgs=6, extra_ms=3600)

            # Turn VLM Rewrite back off cleanly
            if vlm_btn.count() > 0:
                smooth_click(page, vlm_btn, pause_after_ms=250)

            # 5C: Interactive Relevance Feedback (Like +2 / Dislike -1)
            set_caption(
                page,
                "Scene 5/5 · Interactive Relevance Feedback (👍 Like / 👎 Dislike -> Instant Re-ranking)",
            )
            like_btns = page.locator('button[title="Like (Positive Relevance Feedback)"]')
            dislike_btns = page.locator('button[title="Dislike (Negative Relevance Feedback)"]')
            smooth_click(page, like_btns.nth(0), pause_after_ms=400)
            wait_for_search_and_images(page, min_imgs=6, extra_ms=800)
            smooth_click(page, like_btns.nth(1), pause_after_ms=400)
            wait_for_search_and_images(page, min_imgs=6, extra_ms=800)
            smooth_click(page, dislike_btns.nth(3), pause_after_ms=400)
            wait_for_search_and_images(page, min_imgs=6, extra_ms=2600)

            set_caption(page, "PrismSearch — Thank you for watching! (CS419 · 24125010)")
            page.wait_for_timeout(2000)

            video_path = Path(page.video.path())  # type: ignore[union-attr]
            context.close()
            browser.close()

        # Transcode Playwright WebM -> universal H.264 MP4 (1440x900, sharp & compact)
        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
        cmd = [
            ffmpeg_exe,
            "-y",
            "-i",
            str(video_path),
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "23",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(OUTPUT_MP4),
        ]
        print("[ffmpeg] Transcoding to H.264 MP4...")
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

        size_mb = OUTPUT_MP4.stat().st_size / (1024 * 1024)
        print(f"[done] Saved {OUTPUT_MP4} ({size_mb:.2f} MiB)")


if __name__ == "__main__":
    t0 = time.perf_counter()
    main()
    print(f"[done] Total recording + transcode time: {time.perf_counter() - t0:.1f}s")
