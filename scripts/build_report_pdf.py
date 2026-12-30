#!/usr/bin/env python3
"""Render polished bright-tone A4 PDF report (`report/PrismSearch_Report_24125010.pdf`) via Playwright."""

from __future__ import annotations

import base64
import subprocess
from pathlib import Path

import imageio_ffmpeg
from playwright.sync_api import sync_playwright

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEMO_MP4 = PROJECT_ROOT / "demo" / "PrismSearch_demo.mp4"
REPORT_PDF = PROJECT_ROOT / "report" / "PrismSearch_Report_24125010.pdf"


def extract_frame_data_url(ts: str) -> str:
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    proc = subprocess.run(
        [
            ff,
            "-ss",
            ts,
            "-i",
            str(DEMO_MP4),
            "-frames:v",
            "1",
            "-vf",
            "scale=960:-1",
            "-q:v",
            "3",
            "-f",
            "image2pipe",
            "-vcodec",
            "mjpeg",
            "pipe:1",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        check=True,
    )
    b64 = base64.b64encode(proc.stdout).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


def build_html(img_browse: str, img_sketch: str, img_cir: str) -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>PrismSearch Technical Report — 24125010</title>
<style>
  @page {{
    size: A4;
    margin: 13mm 14mm 14mm 14mm;
    @bottom-right {{
      content: "PrismSearch (24125010) · Page " counter(page) " / " counter(pages);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Inter, Roboto, sans-serif;
      font-size: 7.8pt;
      color: #64748b;
    }}
  }}
  * {{ box-sizing: border-box; }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Inter, Roboto, Helvetica, Arial, sans-serif;
    background: #ffffff;
    color: #1e293b;
    font-size: 8.85pt;
    line-height: 1.4;
    margin: 0;
  }}

  /* Bright Editorial Hero */
  .hero {{
    background: linear-gradient(135deg, #f0f9ff 0%, #eef2ff 55%, #f5f3ff 100%);
    color: #0f172a;
    border: 1px solid #c7d2fe;
    border-top: 4px solid #2563eb;
    border-radius: 11px;
    padding: 13px 18px 11px 18px;
    margin-bottom: 11px;
  }}
  .hero-badge {{
    display: inline-block;
    font-size: 7.4pt;
    font-weight: 700;
    letter-spacing: 0.07em;
    text-transform: uppercase;
    color: #1d4ed8;
    background: #dbeafe;
    border: 1px solid #bfdbfe;
    padding: 1.5px 9px;
    border-radius: 999px;
    margin-bottom: 5px;
  }}
  .hero h1 {{
    margin: 1px 0 3px 0;
    font-size: 16.5pt;
    color: #0f172a;
    letter-spacing: -0.02em;
  }}
  .hero p {{
    margin: 0;
    color: #334155;
    font-size: 8.8pt;
  }}
  .meta-row {{
    display: flex;
    flex-wrap: nowrap;
    justify-content: space-between;
    gap: 10px;
    margin-top: 8px;
    padding-top: 6px;
    border-top: 1px solid #cbd5e1;
    font-size: 7.9pt;
    color: #334155;
  }}
  .meta-row span {{ white-space: nowrap; }}
  .meta-row strong {{ color: #0f172a; }}
  .sec-break {{ page-break-before: always; margin-top: 0; }}

  /* Section Headings */
  h2 {{
    font-size: 11.4pt;
    color: #1e3a8a;
    border-bottom: 2px solid #dbeafe;
    padding-bottom: 2px;
    margin: 9px 0 5px 0;
    page-break-after: avoid;
    display: flex;
    align-items: center;
    gap: 7px;
  }}
  h3 {{
    font-size: 9.3pt;
    color: #1d4ed8;
    margin: 6px 0 3px 0;
    page-break-after: avoid;
  }}
  p {{ margin: 0 0 4.5px 0; }}
  ul {{ margin: 2px 0 5px 0; padding-left: 17px; }}
  li {{ margin-bottom: 2px; }}

  /* Layout Grids */
  .grid-2 {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px;
    margin: 7px 0;
  }}
  .grid-3 {{
    display: grid;
    grid-template-columns: 1fr 1fr 1fr;
    gap: 8px;
    margin: 7px 0;
  }}

  /* Light Cards */
  .card {{
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    padding: 7px 10px;
    background: #f8fafc;
    page-break-inside: avoid;
  }}
  .card strong {{ color: #0f172a; }}

  /* Method Cards for Deep Retrieval Core Explanation */
  .method-card {{
    border: 1px solid #dbeafe;
    border-left: 3.5px solid #2563eb;
    border-radius: 8px;
    background: #fbfdff;
    padding: 7px 10.5px;
    margin-bottom: 6px;
    page-break-inside: avoid;
  }}
  .method-card.teal {{
    border-color: #ccfbf1;
    border-left-color: #0d9488;
    background: #f9fefe;
  }}
  .method-card.amber {{
    border-color: #fde68a;
    border-left-color: #d97706;
    background: #fffdf7;
  }}
  .method-card.indigo {{
    border-color: #e0e7ff;
    border-left-color: #4f46e5;
    background: #fcfcff;
  }}
  .method-head {{
    display: flex;
    align-items: center;
    gap: 7px;
    margin-bottom: 4px;
  }}
  .pill {{
    display: inline-block;
    font-size: 7.4pt;
    font-weight: 700;
    letter-spacing: 0.04em;
    padding: 1px 7px;
    border-radius: 999px;
    background: #dbeafe;
    color: #1e40af;
    white-space: nowrap;
  }}
  .pill.teal {{ background: #ccfbf1; color: #115e59; }}
  .pill.amber {{ background: #fef3c7; color: #92400e; }}
  .pill.indigo {{ background: #e0e7ff; color: #3730a3; }}
  .method-title {{
    font-size: 9.7pt;
    font-weight: 700;
    color: #0f172a;
  }}
  .why-box {{
    margin-top: 5px;
    padding: 5px 8px;
    background: #f1f5f9;
    border-radius: 6px;
    font-size: 8.8pt;
    color: #334155;
  }}
  .why-box strong {{ color: #1e3a8a; }}

  /* Bright Screenshot Frames */
  .shot {{
    border: 1px solid #cbd5e1;
    border-radius: 8px;
    overflow: hidden;
    background: #ffffff;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.06);
    page-break-inside: avoid;
  }}
  .shot img {{
    width: 100%;
    display: block;
    border-bottom: 1px solid #e2e8f0;
  }}
  .shot-cap {{
    padding: 5px 8px;
    font-size: 7.8pt;
    color: #334155;
    background: #f8fafc;
    line-height: 1.38;
  }}
  .shot-cap strong {{ color: #0f172a; }}

  /* Tables */
  table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 8.15pt;
    margin: 5px 0 7px 0;
    page-break-inside: avoid;
  }}
  th, td {{
    border: 1px solid #cbd5e1;
    padding: 4px 6.5px;
    text-align: left;
    vertical-align: top;
  }}
  th {{
    background: #eff6ff;
    color: #1e3a8a;
    font-weight: 700;
  }}
  tr:nth-child(even) td {{ background: #f8fafc; }}
  .num {{ text-align: center; font-variant-numeric: tabular-nums; white-space: nowrap; }}
  .hl {{ font-weight: 700; color: #1d4ed8; }}

  /* Bright Code & Formulas */
  code {{
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    font-size: 8.2pt;
    background: #f1f5f9;
    border: 1px solid #e2e8f0;
    padding: 0.5px 4px;
    border-radius: 4px;
    color: #0f172a;
  }}
  pre {{
    background: #f8fafc;
    color: #1e293b;
    border: 1px solid #cbd5e1;
    border-left: 3.5px solid #2563eb;
    padding: 6px 10px;
    border-radius: 8px;
    font-size: 7.8pt;
    line-height: 1.38;
    overflow-x: auto;
    margin: 4px 0 6px 0;
    page-break-inside: avoid;
  }}
  pre code {{
    background: transparent;
    border: none;
    color: inherit;
    padding: 0;
  }}
  .formula {{
    text-align: center;
    font-family: "Times New Roman", Georgia, serif;
    font-style: italic;
    font-size: 9.6pt;
    color: #0f172a;
    background: #f0f9ff;
    border: 1px solid #bae6fd;
    border-radius: 6px;
    padding: 5px 9px;
    margin: 5px 0 3px 0;
  }}
  .callout {{
    border: 1px solid #bfdbfe;
    border-left: 4px solid #2563eb;
    background: #eff6ff;
    color: #1e293b;
    padding: 6px 10px;
    border-radius: 0 8px 8px 0;
    font-size: 8.35pt;
    line-height: 1.4;
    margin: 5px 0;
    page-break-inside: avoid;
  }}
  .callout strong {{ color: #1e3a8a; }}
  .arch-box {{
    border: 1px solid #cbd5e1;
    border-radius: 9px;
    padding: 6px;
    background: #ffffff;
    margin: 5px 0 6px 0;
    page-break-inside: avoid;
  }}
</style>
</head>
<body>

<div class="hero">
  <div class="hero-badge">CS419 — Information Retrieval · Interactive Multimodal Search Assignment</div>
  <h1>PrismSearch: Interactive Multimodal Image Retrieval System</h1>
  <p>Hybrid Semantic–Lexical Search (DBSF), Dual-Edge Sketch Retrieval (SBIR), Composed Image Retrieval (Geodesic SLERP &amp; Optional VLM), Gram-Schmidt Negation, Greedy MMR &amp; Relevance Feedback</p>
  <div class="meta-row">
    <span><strong>Student:</strong> Cao Quang Hung</span>
    <span><strong>Student ID:</strong> 24125010</span>
    <span><strong>Repository:</strong> github.com/caoquanghung/PrismSearch</span>
    <span><strong>Date:</strong> December 2026</span>
  </div>
</div>

<h2>1. System Overview &amp; Interactive Capabilities</h2>
<p>
  <strong>PrismSearch</strong> is a full-stack interactive visual search engine built to bridge the gap between rigid keyword lookup and natural human visual intent. Users can query using natural language, freehand sketches, reference photos, or multimodal combinations—while inspecting live retrieval diagnostics (active modalities, per-stage latency, VLM rewrites, rejected concepts) and browsing up to <strong>25,000 Flickr30k images</strong> (Kaggle GPU mode) or a portable local corpus (offline grading mode).
</p>

<div class="grid-3">
  <div class="card">
    <strong>1. Hybrid Text + Negation</strong><br/>
    Combines dense SigLIP semantics with sparse BM25 (<code>Modifier.IDF</code>) via <strong>DBSF/RRF</strong>. Inline syntax (<code>without X</code>, <code>-tag</code>) triggers orthogonal concept removal.
  </div>
  <div class="card">
    <strong>2. Dual-Edge Sketch (SBIR)</strong><br/>
    Smooth <code>perfect-freehand</code> ink pad with OpenCV auto-crop &amp; adaptive dilation, matched simultaneously against RGB <code>photo</code> and Canny <code>edge</code> embeddings.
  </div>
  <div class="card">
    <strong>3. Composed Retrieval (CIR)</strong><br/>
    Fuses a catalog/uploaded photo or sketch with edit text via <strong>Geodesic SLERP</strong> (&alpha;-slider), plus opt-in <strong>Qwen2.5-VL-3B</strong> rewriting for Vietnamese &amp; complex edits.
  </div>
</div>

<div class="grid-3">
  <div class="shot">
    <img src="{img_browse}" alt="Facet Browsing" />
    <div class="shot-cap"><strong>Facet Browsing (25k Flickr30k):</strong> Dominant color + orientation pre-filtering (4.8 ms).</div>
  </div>
  <div class="shot">
    <img src="{img_sketch}" alt="Sketch SBIR" />
    <div class="shot-cap"><strong>Dual-Edge Sketch SBIR:</strong> 5-stroke bicycle doodle retrieves Top-6 bicycle photos (2.5 ms cached).</div>
  </div>
  <div class="shot">
    <img src="{img_cir}" alt="Composed CIR + Feedback" />
    <div class="shot-cap"><strong>Vietnamese VLM CIR + Feedback:</strong> Day street &rarr; neon night alley without cars + 👍/👎 refine.</div>
  </div>
</div>

<h2>2. End-to-End Architecture &amp; Dual-Profile Strategy</h2>
<p>
  PrismSearch decouples its React/TypeScript frontend from a FastAPI retrieval service across a unified <strong>Dual-Profile Architecture</strong> (<code>PRISM_PROFILE=local | kaggle</code>) with <strong>zero Docker daemons</strong>.
  <em>Why Dual-Profile?</em> Kaggle Free provides <code>2&times;NVIDIA T4</code> (32 GB VRAM) to serve SOTA 1152-D embeddings across 25,000 Flickr30k images during live demoing, but Kaggle sessions expire after 12 hours; maintaining a zero-Docker <code>local</code> profile (<code>ViT-B-16-SigLIP</code>, ~600 MB RAM) guarantees graders can reproduce and test the entire repository offline from <code>24125010.zip</code> on any laptop.
</p>

<div class="arch-box">
<svg viewBox="0 0 820 176" width="100%" xmlns="http://www.w3.org/2000/svg" style="font-family: Inter, -apple-system, sans-serif;">
  <defs>
    <marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#2563eb"/>
    </marker>
  </defs>
  <!-- Frontend -->
  <rect x="8" y="12" width="176" height="152" rx="9" fill="#f0f9ff" stroke="#3b82f6" stroke-width="1.3"/>
  <text x="96" y="32" text-anchor="middle" font-size="10.2" font-weight="700" fill="#1e3a8a">React 19 + Vite + TS</text>
  <rect x="20" y="42" width="152" height="26" rx="5" fill="#ffffff" stroke="#bfdbfe"/>
  <text x="96" y="59" text-anchor="middle" font-size="8.8" fill="#334155">Text / Negation / α Slider</text>
  <rect x="20" y="74" width="152" height="26" rx="5" fill="#ffffff" stroke="#bfdbfe"/>
  <text x="96" y="91" text-anchor="middle" font-size="8.8" fill="#334155">perfect-freehand SketchPad</text>
  <rect x="20" y="106" width="152" height="48" rx="5" fill="#ffffff" stroke="#bfdbfe"/>
  <text x="96" y="125" text-anchor="middle" font-size="8.8" fill="#334155">Dataset Picker · Drag-Drop</text>
  <text x="96" y="142" text-anchor="middle" font-size="8.4" fill="#2563eb" font-weight="600">MMR · Lightbox · 👍/👎</text>

  <!-- Arrow 1 -->
  <line x1="184" y1="88" x2="215" y2="88" stroke="#2563eb" stroke-width="1.7" marker-end="url(#arr)"/>

  <!-- FastAPI + Retrieval Core -->
  <rect x="218" y="12" width="278" height="152" rx="9" fill="#f8fafc" stroke="#94a3b8" stroke-width="1.3"/>
  <text x="357" y="32" text-anchor="middle" font-size="10.2" font-weight="700" fill="#0f172a">FastAPI RetrievalService</text>
  <rect x="230" y="42" width="124" height="46" rx="5" fill="#ffffff" stroke="#cbd5e1"/>
  <text x="292" y="61" text-anchor="middle" font-size="8.8" font-weight="600" fill="#0f172a">Negation Parser +</text>
  <text x="292" y="76" text-anchor="middle" font-size="8.2" fill="#475569">SHA-256 LRU Cache</text>
  <rect x="362" y="42" width="122" height="46" rx="5" fill="#fffbeb" stroke="#f59e0b"/>
  <text x="423" y="61" text-anchor="middle" font-size="8.8" font-weight="600" fill="#92400e">Qwen2.5-VL-3B</text>
  <text x="423" y="76" text-anchor="middle" font-size="8.1" fill="#b45309">Opt-in CIR (cuda:1)</text>
  <rect x="230" y="96" width="254" height="58" rx="5" fill="#eef2ff" stroke="#818cf8"/>
  <text x="357" y="114" text-anchor="middle" font-size="9" font-weight="700" fill="#1e3a8a">OpenCV Preprocess + OpenCLIP SigLIP</text>
  <text x="357" y="129" text-anchor="middle" font-size="8.1" fill="#3730a3">Local: ViT-B-16 (768-D) · Kaggle: SO400M-384 (1152-D)</text>
  <text x="357" y="144" text-anchor="middle" font-size="8.1" fill="#3730a3">Geodesic SLERP · Gram-Schmidt Negation · Rocchio</text>

  <!-- Arrow 2 -->
  <line x1="496" y1="88" x2="527" y2="88" stroke="#2563eb" stroke-width="1.7" marker-end="url(#arr)"/>

  <!-- Storage & Ranking -->
  <rect x="530" y="12" width="282" height="152" rx="9" fill="#f0fdf4" stroke="#10b981" stroke-width="1.3"/>
  <text x="671" y="32" text-anchor="middle" font-size="10.2" font-weight="700" fill="#065f46">Embedded Qdrant + GPU Hot-Cache</text>
  <rect x="542" y="42" width="258" height="54" rx="5" fill="#ffffff" stroke="#a7f3d0"/>
  <text x="671" y="60" text-anchor="middle" font-size="8.8" font-weight="600" fill="#064e3b">Collection: prism_images (3 Named Vectors)</text>
  <text x="671" y="74" text-anchor="middle" font-size="8.1" fill="#047857">1) photo (Cosine) · 2) edge (Canny SBIR)</text>
  <text x="671" y="88" text-anchor="middle" font-size="8.1" fill="#047857">3) bm25 (Sparse Modifier.IDF) + Facet Payload</text>
  <rect x="542" y="104" width="258" height="50" rx="5" fill="#ffffff" stroke="#a7f3d0"/>
  <text x="671" y="122" text-anchor="middle" font-size="8.8" font-weight="600" fill="#064e3b">Vectorized Hybrid Ranking (&lt; 4 ms)</text>
  <text x="671" y="138" text-anchor="middle" font-size="8.1" fill="#047857">Bitmask Pre-Filter · DBSF / RRF · Greedy MMR</text>
</svg>
</div>

<h2 class="sec-break">3. Retrieval Core Methodology &amp; Design Rationale</h2>
<p>
  Every module in PrismSearch's retrieval pipeline was selected to solve a specific failure mode of naive CLIP + vector-DB pipelines—namely lexical blindness, sketch domain gap, negation collapse, hyperspherical distortion, near-duplicate clutter, and interactive serving latency. Below we detail each method and explain <strong>why</strong> it was chosen over alternatives.
</p>

<div class="method-card">
  <div class="method-head">
    <span class="pill">M1 · Representation</span>
    <span class="method-title">OpenCLIP SigLIP Backbone (ViT-B-16-SigLIP Local &amp; ViT-SO400M-14-SigLIP-384 Kaggle)</span>
  </div>
  <p>
    All images, freehand sketches, and text prompts are projected into a single L2-normalized hypersphere &Sopf;<sup>D&minus;1</sup> using Google's <strong>SigLIP</strong> via <code>open_clip_torch</code> (<code>webli</code> weights): <code>768-D</code> at <code>224px</code> in <code>local</code> mode, and <code>1152-D</code> at <code>384px</code> (FP16 on <code>cuda:0</code>) in <code>kaggle</code> mode. An automatic runtime <code>MPS &rarr; CPU</code> fallback guards against Apple Silicon Metal shader mismatches.
  </p>
  <div class="why-box">
    <strong>Why SigLIP instead of standard OpenAI CLIP (ViT-B/32)?</strong> Standard CLIP uses global softmax InfoNCE loss, which couples every image-text pair across the entire batch and weakens fine-grained attribute calibration. SigLIP replaces softmax with a <em>pairwise sigmoid loss</em>, yielding noticeably tighter zero-shot alignment on descriptive prompts and sketches. Moreover, <code>ViT-SO400M-14-384</code> produces <strong>729 patch tokens/image</strong> (27&times;27) versus only 49 tokens in ViT-B/32—preserving small objects, background details, and thin sketch contours that coarse patches erase.
  </div>
</div>

<div class="method-card teal">
  <div class="method-head">
    <span class="pill teal">M2 · Storage &amp; Speed</span>
    <span class="method-title">Embedded Qdrant Multi-Vector Store + FP16 GPU / BLAS Hot-Cache</span>
  </div>
  <p>
    Each catalog image is persisted inside an <strong>Embedded Qdrant</strong> collection (<code>QdrantClient(path="data/qdrant")</code>) with <strong>three named vectors</strong> (dense <code>photo</code>, dense <code>edge</code>, and sparse <code>bm25</code> with <code>Modifier.IDF</code>) plus structured facet payloads (category, dominant color, orientation, tags). On server startup, <code>_HotInMemoryIndex</code> hydrates those exact vectors into a contiguous <strong>FP16 CUDA matrix</strong> (<code>cuda:0</code>, or NumPy BLAS on CPU) alongside an in-memory BM25 inverted index and facet bitmask arrays.
  </p>
  <div class="why-box">
    <strong>Why Embedded Qdrant + Hot-Cache instead of FAISS, Marqo, or Weaviate?</strong> (1) Kaggle notebooks forbid Docker daemons, immediately disqualifying container-based engines like Marqo, Weaviate Server, and Vespa. (2) Pure FAISS lacks native sparse BM25 vectors and unified metadata pre-filtering, forcing brittle glue code. (3) Embedded Qdrant persists cleanly to a portable folder (mountable as a Kaggle Dataset for 3-second cold starts), while our <code>_HotInMemoryIndex</code> bypasses Python/SQLite per-query loops in Qdrant Local Mode—slashing 25k-image ranking latency from <strong>696 ms down to &lt; 4 ms</strong> while keeping Qdrant as disk source-of-truth.
  </div>
</div>

<div class="method-card teal">
  <div class="method-head">
    <span class="pill teal">M3 · Hybrid Ranking</span>
    <span class="method-title">Distribution-Based Score Fusion (DBSF) + Single-Stage Metadata Pre-Filtering</span>
  </div>
  <p>
    For text-bearing queries, PrismSearch retrieves top candidates concurrently from the dense SigLIP branch and the sparse BM25 lexical branch (over captions and tags). Rather than relying solely on ranks, <strong>DBSF</strong> z-normalizes each branch using its mean &mu; and standard deviation &sigma; before summing:
  </p>
  <div class="formula">
    s&#770;<sub>m</sub>(d) = clip(&nbsp;[ s<sub>m</sub>(d) &minus; (&mu;<sub>m</sub> &minus; 3&sigma;<sub>m</sub>) ] / (6&sigma;<sub>m</sub>),&nbsp; 0,&nbsp; 1 ), &nbsp;&nbsp;&nbsp;&nbsp;
    S<sub>DBSF</sub>(d) = w<sub>dense</sub> &middot; s&#770;<sub>dense</sub>(d) + w<sub>bm25</sub> &middot; s&#770;<sub>bm25</sub>(d)
  </div>
  <p>
    (Single-hit BM25 matches where &sigma; &approx; 0 are mapped to a calibrated <code>0.75</code> boost; <strong>RRF</strong> is also exposed in the UI Engine Controls for direct ablation.) Facet constraints (color, orientation, category) are applied via <strong>bitmask pre-filtering</strong> prior to top-K selection.
  </p>
  <div class="why-box">
    <strong>Why Hybrid DBSF + Pre-Filtering over Dense-Only or Post-Filtering?</strong> Dense encoders capture high-level visual aesthetics ("golden hour mountain") but often miss exact lexical terms or rare tags ("latte", specific colors/nouns). Combining dense + BM25 via <strong>DBSF</strong> preserves score-margin confidence that rank-only <strong>RRF</strong> throws away—lifting Text <code>R@1</code> by <strong>+21.7%</strong> over dense-only and <strong>+6.7%</strong> over RRF in our ablation. Pre-filtering before scoring guarantees the requested top-K quota is always filled even on rare facet combinations (unlike post-filtering, which truncates results).
  </div>
</div>

<div class="method-card indigo">
  <div class="method-head">
    <span class="pill indigo">M4 · Sketch SBIR</span>
    <span class="method-title">Zero-Shot Dual-Edge Sketch Retrieval (perfect-freehand + OpenCV + Dual photo/edge Vectors)</span>
  </div>
  <p>
    On the frontend, <code>perfect-freehand</code> captures pressure-simulated tapered strokes and exports compact PNG payloads. On the backend, <code>opencv-python-headless</code> automatically locates the ink bounding box, crops out empty canvas margin, applies <strong>adaptive morphological dilation</strong> (thickening thin strokes proportionally to crop size), and centers the sketch on a clean canvas. Offline during indexing, every photo also passes through median-anchored <strong>Canny edge detection</strong> (inverted black-on-white contour map) and is encoded into Qdrant's <code>edge</code> vector using the <em>same</em> SigLIP encoder. At query time, sketch similarity fuses both dense branches: <code>S<sub>SBIR</sub> = 0.45 &middot; cos(q, v<sub>photo</sub>) + 0.55 &middot; cos(q, v<sub>edge</sub>)</code>.
  </p>
  <div class="why-box">
    <strong>Why Dual-Edge Proxy instead of raw sketch-to-photo matching or a separate SBIR CNN?</strong> Raw user doodles fail against RGB photos for two reasons: (a) small uncropped strokes vanish after 224px/384px downsampling, and (b) photos contain rich color/texture whereas sketches encode pure structural geometry. Adding a dedicated trained SBIR backbone would double VRAM usage and break zero-shot generalization. Our Canny <code>edge</code> proxy closes the texture domain gap with <strong>0 MB extra model weights</strong> and nearly doubles SBIR <code>mAP@10</code> (<code>0.348 &rarr; 0.689</code>).
  </div>
</div>

<div class="method-card amber">
  <div class="method-head">
    <span class="pill amber">M5 · Composed CIR</span>
    <span class="method-title">Two-Tier Composed Retrieval: Geodesic SLERP (&lt; 0.1 ms) + Opt-in Qwen2.5-VL-3B Rewriter</span>
  </div>
  <p>
    When a user combines a reference photo/sketch with modification text (e.g., clicking <em>Modify</em> on a daytime street and typing <em>"neon lights at night"</em>), Tier 1 interpolates the unit vectors along the geodesic arc of &Sopf;<sup>D&minus;1</sup> controlled by the interactive <code>&alpha;</code>-slider (<code>&Omega; = arccos(v<sub>vis</sub>&middot;v<sub>txt</sub>)</code>):
  </p>
  <div class="formula">
    SLERP(v<sub>vis</sub>, v<sub>txt</sub>; &alpha;) = [ sin(&alpha;&Omega;) / sin(&Omega;) ] v<sub>vis</sub> + [ sin((1&minus;&alpha;)&Omega;) / sin(&Omega;) ] v<sub>txt</sub>
  </div>
  <p>
    For complex spatial/relational edits or <strong>Vietnamese queries</strong>, Tier 2 offers an <strong>opt-in VLM Rewrite</strong> toggle powered by <code>Qwen/Qwen2.5-VL-3B-Instruct</code> on Kaggle's second GPU (<code>cuda:1</code>, <code>max_new_tokens=72</code>, SHA-256 cached). The VLM visually inspects the reference image plus user edit instruction and outputs a structured JSON object containing a clean English target description and extracted negative concepts fed back into Tier 1 + Hybrid Search.
  </p>
  <div class="why-box">
    <strong>Why Two-Tier SLERP + Opt-in VLM instead of LERP or Always-On VLM?</strong> Linear interpolation (LERP) cuts chords through the interior of the unit sphere, distorting angular steps near &alpha; &isin; {0, 1}; SLERP preserves constant angular velocity on &Sopf;<sup>D&minus;1</sup> in &lt; 0.1 ms. Meanwhile, keeping the 3B VLM <em>opt-in</em> (and cached) gives users multilingual &amp; reasoning superpowers on demand without penalizing everyday text/sketch latency (avoiding 2&ndash;40 s autoregressive VLM stalls on standard queries).
  </div>
</div>

<div class="method-card">
  <div class="method-head">
    <span class="pill">M6 · Negation</span>
    <span class="method-title">Auto Negation Parser + Gram-Schmidt Orthogonal Vector Rejection</span>
  </div>
  <p>
    PrismSearch automatically parses linguistic negations from natural queries (<code>without X</code>, <code>no X</code>, <code>not X</code>, <code>-keyword</code>) as well as the dedicated <em>Exclude Concept</em> field. Each forbidden concept is encoded into unit vector <code>v<sub>neg</sub></code> and geometrically projected out of the query vector via <strong>Gram-Schmidt orthogonal rejection</strong> plus a mild repulsion term (&gamma; = 1.0, &beta;<sub>rep</sub> = 0.20):
  </p>
  <div class="formula">
    q<sub>&perp;</sub> = norm(&nbsp;q &minus; &gamma; &middot; max(0, q &middot; v<sub>neg</sub>) v<sub>neg</sub> &minus; &beta;<sub>rep</sub> v<sub>neg</sub>&nbsp;)
  </div>
  <div class="why-box">
    <strong>Why Orthogonal Vector Rejection instead of feeding "without snow" directly to SigLIP?</strong> Contrastive VLMs suffer from a well-documented "bag-of-concepts" bias: encoding <code>"forest without snow"</code> strongly activates the <code>"snow"</code> token and actually retrieves <em>more</em> snowy forests! Explicit orthogonal projection guarantees <code>q<sub>&perp;</sub> &middot; v<sub>neg</sub> &le; 0</code>, mathematically suppressing images along the forbidden semantic axis while preserving the orthogonal positive scene features.
  </div>
</div>

<div class="method-card indigo">
  <div class="method-head">
    <span class="pill indigo">M7 · Refinement</span>
    <span class="method-title">Greedy MMR Diversification, Rocchio Relevance Feedback &amp; Multi-Layer Caching</span>
  </div>
  <p>
    To prevent top-K results from collapsing into near-duplicate burst shots, PrismSearch over-fetches a 4&times; candidate pool and runs vectorized <strong>Greedy Maximal Marginal Relevance (MMR)</strong> controlled by the user's diversity slider (<code>&lambda; = 1 &minus; diversity</code>):
  </p>
  <div class="formula">
    d<sup>*</sup> = argmax<sub>d &isin; C &#8726; S</sub> [&nbsp;&lambda; &middot; rel&#770;(d) &minus; (1 &minus; &lambda;) &middot; max<sub>j &isin; S</sub> cos(v<sub>d</sub>, v<sub>j</sub>)&nbsp;]
  </div>
  <p>
    Clicking <strong>👍 / 👎</strong> on result cards applies interactive <strong>Rocchio centroid shift</strong> (pulling toward liked embeddings with <code>w<sub>+</sub>=0.35</code> and pushing away from disliked ones with <code>w<sub>&minus;</sub>=0.25</code>). Finally, dual <strong>SHA-256 LRU caches</strong> (512 embeddings + 256 VLM rewrites), 120 ms UI slider debounce, background lifespan warmup, and <code>Cache-Control: max-age=86400</code> WebP/JPEG static thumbnails keep interactive re-ranking around <strong>3.5 ms</strong>.
  </p>
  <div class="why-box">
    <strong>Why MMR + Rocchio + LRU Caching?</strong> Real photo collections (Flickr30k) contain redundant sequences of the same event; MMR lets users trade precision for visual breadth instantaneously. Rocchio feedback closes the human-in-the-loop IR cycle without retraining. Caching ensures dragging the &alpha;-slider, MMR slider, or toggling facets triggers <code>0 ms</code> GPU re-encoding.
  </div>
</div>

<h3>Summary of Retrieval Core Design Trade-Offs</h3>
<table>
  <thead>
    <tr>
      <th style="width:19%;">Pipeline Stage</th>
      <th style="width:27%;">Chosen Technique</th>
      <th style="width:23%;">Alternative Rejected</th>
      <th>Primary Reason for Selection</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>Encoder</strong></td>
      <td>SigLIP (<code>ViT-B-16</code> / <code>SO400M-384</code>)</td>
      <td>OpenAI CLIP ViT-B/32</td>
      <td>Sigmoid loss &amp; 729 tokens/img preserve fine details &amp; sketch geometry.</td>
    </tr>
    <tr>
      <td><strong>Index Engine</strong></td>
      <td>Embedded Qdrant + FP16 Hot-Cache</td>
      <td>Marqo / Weaviate / Pure FAISS</td>
      <td>Zero Docker (runs on Kaggle &amp; laptops), native multi-vector + &lt;4 ms rank.</td>
    </tr>
    <tr>
      <td><strong>Hybrid Fusion</strong></td>
      <td>DBSF (Dense + Sparse BM25 IDF)</td>
      <td>Dense-only or Rank-only RRF</td>
      <td>Preserves score margins; +21.7% R@1 over dense-only, +6.7% over RRF.</td>
    </tr>
    <tr>
      <td><strong>Sketch SBIR</strong></td>
      <td>OpenCV Dilation + Dual Photo/Edge</td>
      <td>Raw sketch / Separate SBIR CNN</td>
      <td>Bridges texture gap with 0 MB extra neural RAM; ~2&times; SBIR mAP@10.</td>
    </tr>
    <tr>
      <td><strong>CIR Fusion</strong></td>
      <td>Geodesic SLERP + Opt-in Qwen2.5-VL</td>
      <td>LERP / Always-on VLM</td>
      <td>Constant-angle fusion (&lt;0.1 ms) + multilingual/complex edits on demand.</td>
    </tr>
    <tr>
      <td><strong>Negation</strong></td>
      <td>Parser + Gram-Schmidt Rejection</td>
      <td>Raw text prompt ("without X")</td>
      <td>Eliminates VLM bag-of-concepts bias by zeroing forbidden projection.</td>
    </tr>
  </tbody>
</table>

<h2>4. Empirical Evaluation &amp; Performance Benchmarks</h2>
<p>
  All metrics below were directly measured (not simulated): retrieval quality was benchmarked locally via <code>scripts/evaluate_retrieval.py</code> (LRU cache cleared per suite) on <code>N=100</code> real Creative Commons Openverse images (<code>ViT-B-16-SigLIP</code>), and live server latency was recorded via in-process <code>time.perf_counter()</code> instrumentation (<code>QueryDiagnostics</code>) on <strong>25,000 Flickr30k images</strong> hosted on Kaggle <code>2&times;T4</code> (<code>ViT-SO400M-14-SigLIP-384</code>).
</p>

<div class="grid-2">
  <div>
    <h3>Ablation Quality (Local <code>ViT-B-16-SigLIP</code>, N=100)</h3>
    <table>
      <thead>
        <tr><th>Configuration</th><th class="num">R@1</th><th class="num">R@5</th><th class="num">mAP@10</th></tr>
      </thead>
      <tbody>
        <tr><td>Text · Dense-only (60q)</td><td class="num">0.683</td><td class="num">0.900</td><td class="num">0.779</td></tr>
        <tr><td>Text · Hybrid RRF (60q)</td><td class="num">0.833</td><td class="num">0.983</td><td class="num">0.903</td></tr>
        <tr><td class="hl">Text · Hybrid DBSF (60q)</td><td class="num hl">0.900</td><td class="num hl">1.000</td><td class="num hl">0.932</td></tr>
        <tr><td>SBIR · Photo-only (20q)</td><td class="num">0.200</td><td class="num">0.550</td><td class="num">0.348</td></tr>
        <tr><td class="hl">SBIR · Dual Photo+Edge (20q)</td><td class="num hl">0.500</td><td class="num hl">0.900</td><td class="num hl">0.689</td></tr>
      </tbody>
    </table>
  </div>
  <div>
    <h3>Server-Side Latency (Kaggle 2&times;T4, N=25,000)</h3>
    <table>
      <thead>
        <tr><th>Query Type</th><th class="num">Encode</th><th class="num">Rank</th><th class="num">Total</th></tr>
      </thead>
      <tbody>
        <tr><td>Browse + Facet Filter</td><td class="num">0.0 ms</td><td class="num">4.7 ms</td><td class="num hl">4.8 ms</td></tr>
        <tr><td>New Hybrid Text (DBSF)</td><td class="num">17.2 ms</td><td class="num">1.6 ms</td><td class="num hl">18.9 ms</td></tr>
        <tr><td>Cached Text + MMR (0.75)</td><td class="num">0.3 ms</td><td class="num">3.1 ms</td><td class="num hl">3.5 ms</td></tr>
        <tr><td>Freehand Sketch (Dual-Edge)</td><td class="num">~90 ms*</td><td class="num">2.3 ms</td><td class="num hl">92.8 ms</td></tr>
        <tr><td>Image Similar / Recommend</td><td class="num">0.0 ms</td><td class="num">1.5 ms</td><td class="num hl">1.5 ms</td></tr>
      </tbody>
    </table>
  </div>
</div>

<div class="callout">
  <strong>Measurement Protocol &amp; Scope Notes:</strong>
  (1) <em>Ablation probes</em> are automated synthetic ground-truth probes rather than human-annotated query splits: Text queries (<code>60</code>) use each image's caption title to retrieve its source ID (which favors lexical BM25 fusion), and SBIR queries (<code>20</code>) use OpenCV Canny edge contours extracted from source photos as sketch proxies.
  (2) <em>Production latency</em> reflects <strong>server-side GPU/BLAS compute</strong> after warmup (excluding ~60&ndash;150 ms Cloudflare Tunnel network RTT and initial cold model load). <sup>*</sup>For Dual-Edge Sketch, <code>92.8 ms</code> total was measured on a cold bicycle doodle and <code>2.3 ms</code> rank was observed on cached sketch hits (encode <code>~90 ms</code> derived as <code>92.8 &minus; 2.3</code>). Adding Hot-Cache cut 25k ranking from <code>696.0 ms</code> down to <strong><code>1.5&ndash;3.5 ms</code></strong>.
</div>

<h2>5. Setup &amp; Interactive Usage Guide</h2>

<h3>Option A — Local Offline Setup (Recommended for Grading from <code>24125010.zip</code>)</h3>
<pre><code># 1. Install Python 3.12 dependencies (FastAPI, Embedded Qdrant, OpenCV) &amp; React frontend
make setup

# 2a. Instant 0-MB smoke run (synthetic dataset + deterministic mock encoder)
make seed &amp;&amp; make index-mock

# 2b. Full semantic retrieval (PyTorch + OpenCLIP ViT-B-16-SigLIP + real Openverse photos)
make setup-ml &amp;&amp; make dataset-local &amp;&amp; make index

# 3. Launch Backend (Terminal 1 -&gt; :8000) &amp; Frontend (Terminal 2 -&gt; :5173)
make backend
make frontend</code></pre>

<h3>Option B — Kaggle <code>2&times;T4</code> SOTA Mode (25,000 Flickr30k Images)</h3>
<ul>
  <li>Run <code>notebooks/01_kaggle_build_qdrant_index.ipynb</code> on Kaggle (<code>GPU T4 x2</code>) to build the <code>ViT-SO400M-14-SigLIP-384</code> Qdrant bundle, then run <code>notebooks/02_kaggle_prism_server.ipynb</code> to publish a Cloudflare Quick Tunnel URL.</li>
  <li>On <code>http://127.0.0.1:5173</code>, click <strong>Local API</strong> (top-right) &rarr; paste the <code>https://*.trycloudflare.com</code> URL &rarr; click <strong>Apply Endpoint</strong>.</li>
</ul>

<h3>Interactive Workflow</h3>
<ul>
  <li><strong>Text, Negation &amp; Diversity:</strong> Enter prompts (e.g., <code>sunny ocean beach without people -crowd</code>) or fill <em>Exclude Concept</em>; adjust <strong>Result Diversity (MMR)</strong> to eliminate near-duplicates, or open <em>Engine Controls</em> to compare DBSF vs. RRF.</li>
  <li><strong>Freehand Sketch:</strong> Switch to <strong>Sketch</strong> and draw with tapered multi-color ink (Undo/Clear supported); results refresh automatically after each stroke via Dual Photo+Edge SBIR.</li>
  <li><strong>Image &amp; Composed Search (CIR):</strong> Switch to <strong>Image</strong> to select a 1-click sample (<em>Pick from Dataset</em>), drag-and-drop any local image onto the page, or click <strong>Modify</strong> on any result card. Add edit text, tune the <strong>SLERP (&alpha;)</strong> slider, or enable <strong>VLM Rewrite</strong> for Vietnamese/complex edits.</li>
  <li><strong>Browse &amp; Refine:</strong> Filter by Dominant Color or Orientation, inspect full-resolution photos &amp; color palettes in the <strong>Lightbox</strong> (<code>&larr; / &rarr; / Esc</code>), load additional pages via <strong>Load More</strong>, and click <strong>👍 / 👎</strong> for live Rocchio refinement.</li>
</ul>

<h2>6. Explicit Declarations: Retrieval Core &amp; AI Tools Used</h2>
<div class="grid-2">
  <div class="card">
    <strong>Open-Source Retrieval Core Used</strong>
    <ul>
      <li><code>open_clip_torch</code>: <strong>ViT-B-16-SigLIP</strong> (768-D, local) &amp; <strong>ViT-SO400M-14-SigLIP-384</strong> (1152-D, Kaggle FP16).</li>
      <li><code>qdrant-client</code> (Embedded Local Mode): Multi-vector disk store (<code>photo</code>, <code>edge</code>, sparse <code>bm25</code> with <code>Modifier.IDF</code>) + FP16 GPU/BLAS Hot-Cache.</li>
      <li><code>opencv-python-headless</code> &amp; <code>perfect-freehand</code>: Ink dilation, bounding-box crop &amp; Canny edge contour extraction.</li>
      <li><code>transformers</code> (<code>Qwen/Qwen2.5-VL-3B-Instruct</code>): Optional Kaggle <code>cuda:1</code> CIR query rewriter.</li>
      <li>Custom NumPy math: Geodesic SLERP, Gram-Schmidt Orthogonal Negation, Vectorized DBSF/RRF &amp; Greedy MMR.</li>
    </ul>
  </div>
  <div class="card">
    <strong>AI Tools Used in Development</strong>
    <ul>
      <li><strong>Tool:</strong> <strong>Google Antigravity</strong> (AI Coding Assistant).</li>
      <li><strong>Used For:</strong> Scaffolding the FastAPI + React/Vite/TypeScript monorepo, typed Pydantic/TS schemas, Embedded Qdrant + Hot-Cache engine, OpenCV preprocessing, Playwright demo recorder, <code>10/10</code> pytest suite, and report layout.</li>
      <li><strong>Human Ownership:</strong> Architecture trade-off decisions (<code>docs/DECISION_LOG.md</code>), dataset curation, Kaggle <code>2&times;T4</code> 25k indexing &amp; hosting, mathematical verification (SLERP, Orthogonal Rejection, DBSF, MMR), and end-to-end evaluation.</li>
    </ul>
  </div>
</div>

</body>
</html>
"""


def main() -> None:
    if not DEMO_MP4.exists():
        raise SystemExit(f"Demo video not found at {DEMO_MP4}. Run scripts/record_demo.py first.")

    REPORT_PDF.parent.mkdir(parents=True, exist_ok=True)

    # Extract 3 verified showcase frames from demo/PrismSearch_demo.mp4
    img_browse = extract_frame_data_url("00:00:08")
    img_sketch = extract_frame_data_url("00:00:48")
    img_cir = extract_frame_data_url("00:01:40")

    html = build_html(img_browse, img_sketch, img_cir)

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page()
        page.set_content(html, wait_until="load")
        page.pdf(
            path=str(REPORT_PDF),
            format="A4",
            print_background=True,
            margin={"top": "11mm", "right": "12mm", "bottom": "11.5mm", "left": "12mm"},
        )
        browser.close()

    size_kb = REPORT_PDF.stat().st_size / 1024
    print(f"[report] Generated {REPORT_PDF} ({size_kb:.1f} KiB)")


if __name__ == "__main__":
    main()
