#!/usr/bin/env python3
"""Render polished A4 PDF report (`report/PrismSearch_Report_24125010.pdf`) via Playwright."""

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
<title>PrismSearch Report — 24125010</title>
<style>
  @page {{
    size: A4;
    margin: 14mm 14mm 15mm 14mm;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Inter, Roboto, Helvetica, Arial, sans-serif;
    color: #0f172a;
    font-size: 10pt;
    line-height: 1.48;
    margin: 0;
  }}
  .hero {{
    background: linear-gradient(135deg, #0f172a 0%, #1e1b4b 60%, #312e81 100%);
    color: #f8fafc;
    border-radius: 12px;
    padding: 18px 22px;
    margin-bottom: 14px;
  }}
  .hero-badge {{
    display: inline-block;
    font-size: 8pt;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #c7d2fe;
    background: rgba(99, 102, 241, 0.25);
    border: 1px solid rgba(165, 180, 252, 0.35);
    padding: 2px 9px;
    border-radius: 999px;
    margin-bottom: 6px;
  }}
  .hero h1 {{
    margin: 2px 0 4px 0;
    font-size: 18pt;
    letter-spacing: -0.02em;
  }}
  .hero p {{
    margin: 0;
    color: #cbd5e1;
    font-size: 9.5pt;
  }}
  .meta-row {{
    display: flex;
    flex-wrap: wrap;
    gap: 16px;
    margin-top: 10px;
    padding-top: 8px;
    border-top: 1px solid rgba(255,255,255,0.14);
    font-size: 8.8pt;
    color: #e2e8f0;
  }}
  h2 {{
    font-size: 12.2pt;
    color: #1e1b4b;
    border-bottom: 2px solid #e0e7ff;
    padding-bottom: 3px;
    margin: 14px 0 8px 0;
    page-break-after: avoid;
  }}
  h3 {{
    font-size: 10.2pt;
    color: #312e81;
    margin: 10px 0 4px 0;
    page-break-after: avoid;
  }}
  p {{ margin: 0 0 7px 0; }}
  ul {{ margin: 3px 0 8px 0; padding-left: 18px; }}
  li {{ margin-bottom: 3px; }}
  .grid-2 {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px;
    margin: 8px 0;
  }}
  .grid-3 {{
    display: grid;
    grid-template-columns: 1fr 1fr 1fr;
    gap: 8px;
    margin: 8px 0;
  }}
  .card {{
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    padding: 9px 11px;
    background: #f8fafc;
    page-break-inside: avoid;
  }}
  .card strong {{ color: #1e293b; }}
  .shot {{
    border: 1px solid #cbd5e1;
    border-radius: 8px;
    overflow: hidden;
    background: #0f172a;
    page-break-inside: avoid;
  }}
  .shot img {{
    width: 100%;
    display: block;
  }}
  .shot-cap {{
    padding: 5px 8px;
    font-size: 8pt;
    color: #e2e8f0;
    background: #1e293b;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 8.6pt;
    margin: 7px 0 10px 0;
    page-break-inside: avoid;
  }}
  th, td {{
    border: 1px solid #cbd5e1;
    padding: 5px 7px;
    text-align: left;
    vertical-align: top;
  }}
  th {{
    background: #eef2ff;
    color: #1e1b4b;
    font-weight: 700;
  }}
  tr:nth-child(even) td {{ background: #f8fafc; }}
  .num {{ text-align: center; font-variant-numeric: tabular-nums; white-space: nowrap; }}
  .hl {{ font-weight: 700; color: #1d4ed8; }}
  code {{
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    font-size: 8.4pt;
    background: #f1f5f9;
    padding: 1px 4px;
    border-radius: 4px;
    color: #0f172a;
  }}
  pre {{
    background: #0f172a;
    color: #e2e8f0;
    padding: 9px 12px;
    border-radius: 8px;
    font-size: 8.1pt;
    line-height: 1.42;
    overflow-x: auto;
    margin: 6px 0 9px 0;
    page-break-inside: avoid;
  }}
  pre code {{
    background: transparent;
    color: inherit;
    padding: 0;
  }}
  .callout {{
    border-left: 3.5px solid #4f46e5;
    background: #eef2ff;
    padding: 8px 11px;
    border-radius: 0 8px 8px 0;
    font-size: 9pt;
    margin: 8px 0;
    page-break-inside: avoid;
  }}
  .formula {{
    text-align: center;
    font-family: "Times New Roman", Georgia, serif;
    font-style: italic;
    font-size: 10.2pt;
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 6px;
    padding: 6px 10px;
    margin: 6px 0;
  }}
  .page-break {{ page-break-before: always; }}
  .arch-box {{
    border: 1px solid #cbd5e1;
    border-radius: 8px;
    padding: 8px;
    background: #ffffff;
    margin: 6px 0 10px 0;
    page-break-inside: avoid;
  }}
</style>
</head>
<body>

<div class="hero">
  <div class="hero-badge">CS419 — Information Retrieval · Interactive Search Interface Assignment</div>
  <h1>PrismSearch: Interactive Multimodal Image Retrieval System</h1>
  <p>Hybrid Text, Freehand Sketch (Dual-Edge SBIR), Image-to-Image, Composed Image Retrieval (SLERP &amp; VLM Rewrite), Orthogonal Negation, MMR Diversity &amp; Relevance Feedback</p>
  <div class="meta-row">
    <span><strong>Student:</strong> Cao Quang Hung</span>
    <span><strong>Student ID:</strong> 24125010</span>
    <span><strong>Repository:</strong> github.com/caoquanghung/PrismSearch</span>
    <span><strong>Date:</strong> December 2026</span>
  </div>
</div>

<h2>1. What the System Does</h2>
<p>
  <strong>PrismSearch</strong> is a full-stack interactive visual search interface designed to overcome the limits of single-modality keyword search.
  Users can submit heterogeneous queries, inspect real-time retrieval diagnostics (active modalities, latency breakdown, rewritten prompts, rejected concepts),
  and iteratively refine or browse results across up to <strong>25,000 Flickr30k images</strong> (Kaggle GPU mode) or a lightweight local corpus (offline grading mode).
</p>

<div class="grid-3">
  <div class="card">
    <strong>1. Hybrid Text + Negation</strong><br/>
    Combines SigLIP semantic vectors with sparse BM25 (<code>Modifier.IDF</code>) via <strong>DBSF/RRF</strong>. Inline syntax (<code>without X</code>, <code>-tag</code>) triggers Gram-Schmidt orthogonal vector rejection.
  </div>
  <div class="card">
    <strong>2. Dual-Edge Sketch (SBIR)</strong><br/>
    Smooth <code>perfect-freehand</code> ink pad with OpenCV bounding-box crop &amp; adaptive dilation, matched simultaneously against RGB <code>photo</code> and Canny <code>edge</code> embeddings.
  </div>
  <div class="card">
    <strong>3. Composed Retrieval (CIR)</strong><br/>
    Fuses a catalog/uploaded photo or sketch with modification text using <strong>Geodesic SLERP</strong> (&alpha;-slider), plus optional <strong>Qwen2.5-VL-3B</strong> rewriting for Vietnamese/complex edits.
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

<h2>2. Retrieval Core &amp; System Architecture</h2>
<p>
  PrismSearch adopts an <strong>Open-Source-First Dual-Profile Architecture</strong> (<code>PRISM_PROFILE=local | kaggle</code>) on a single FastAPI + React/TypeScript codebase, requiring <strong>zero Docker daemons</strong>.
</p>

<div class="arch-box">
<svg viewBox="0 0 820 175" width="100%" xmlns="http://www.w3.org/2000/svg" style="font-family: Inter, sans-serif;">
  <defs>
    <marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#4f46e5"/>
    </marker>
  </defs>
  <!-- Frontend -->
  <rect x="8" y="14" width="175" height="148" rx="8" fill="#eef2ff" stroke="#6366f1" stroke-width="1.4"/>
  <text x="95" y="34" text-anchor="middle" font-size="10.5" font-weight="700" fill="#1e1b4b">React 19 + Vite + TS</text>
  <rect x="20" y="44" width="151" height="26" rx="5" fill="#fff" stroke="#c7d2fe"/>
  <text x="95" y="61" text-anchor="middle" font-size="9" fill="#334155">Text / Negation / α Slider</text>
  <rect x="20" y="76" width="151" height="26" rx="5" fill="#fff" stroke="#c7d2fe"/>
  <text x="95" y="93" text-anchor="middle" font-size="9" fill="#334155">perfect-freehand SketchPad</text>
  <rect x="20" y="108" width="151" height="44" rx="5" fill="#fff" stroke="#c7d2fe"/>
  <text x="95" y="126" text-anchor="middle" font-size="9" fill="#334155">Dataset Picker · Drag-Drop</text>
  <text x="95" y="141" text-anchor="middle" font-size="8.5" fill="#4f46e5">MMR · Lightbox · 👍/👎</text>

  <!-- Arrow 1 -->
  <line x1="183" y1="88" x2="215" y2="88" stroke="#4f46e5" stroke-width="1.8" marker-end="url(#arr)"/>

  <!-- FastAPI + Encoders -->
  <rect x="218" y="14" width="275" height="148" rx="8" fill="#f8fafc" stroke="#64748b" stroke-width="1.4"/>
  <text x="355" y="34" text-anchor="middle" font-size="10.5" font-weight="700" fill="#0f172a">FastAPI RetrievalService</text>
  <rect x="230" y="44" width="122" height="44" rx="5" fill="#fff" stroke="#cbd5e1"/>
  <text x="291" y="62" text-anchor="middle" font-size="9" font-weight="600" fill="#0f172a">Query Parser +</text>
  <text x="291" y="76" text-anchor="middle" font-size="8.5" fill="#475569">SHA-256 LRU Cache</text>
  <rect x="360" y="44" width="122" height="44" rx="5" fill="#fef3c7" stroke="#f59e0b"/>
  <text x="421" y="62" text-anchor="middle" font-size="9" font-weight="600" fill="#92400e">Qwen2.5-VL-3B</text>
  <text x="421" y="76" text-anchor="middle" font-size="8.2" fill="#78350f">Optional CIR (cuda:1)</text>
  <rect x="230" y="98" width="252" height="54" rx="5" fill="#e0e7ff" stroke="#6366f1"/>
  <text x="356" y="116" text-anchor="middle" font-size="9.2" font-weight="700" fill="#1e1b4b">OpenCV Preprocess + OpenCLIP SigLIP</text>
  <text x="356" y="131" text-anchor="middle" font-size="8.3" fill="#312e81">Local: ViT-B-16-SigLIP (768-D) · Kaggle: SO400M-384 (1152-D)</text>
  <text x="356" y="144" text-anchor="middle" font-size="8.3" fill="#312e81">Geodesic SLERP + Orthogonal Negation + Rocchio</text>

  <!-- Arrow 2 -->
  <line x1="493" y1="88" x2="525" y2="88" stroke="#4f46e5" stroke-width="1.8" marker-end="url(#arr)"/>

  <!-- Storage & Ranking -->
  <rect x="528" y="14" width="284" height="148" rx="8" fill="#ecfdf5" stroke="#10b981" stroke-width="1.4"/>
  <text x="670" y="34" text-anchor="middle" font-size="10.5" font-weight="700" fill="#065f46">Embedded Qdrant + GPU Hot-Cache</text>
  <rect x="540" y="44" width="260" height="52" rx="5" fill="#fff" stroke="#a7f3d0"/>
  <text x="670" y="61" text-anchor="middle" font-size="9" font-weight="600" fill="#064e3b">Collection: prism_images (3 Named Vectors)</text>
  <text x="670" y="75" text-anchor="middle" font-size="8.3" fill="#047857">1) photo (Cosine) · 2) edge (Canny SBIR)</text>
  <text x="670" y="88" text-anchor="middle" font-size="8.3" fill="#047857">3) bm25 (Sparse Modifier.IDF) + Payload Facets</text>
  <rect x="540" y="104" width="260" height="48" rx="5" fill="#fff" stroke="#a7f3d0"/>
  <text x="670" y="122" text-anchor="middle" font-size="9" font-weight="600" fill="#064e3b">Hybrid Fusion &amp; Diversification (&lt; 4 ms)</text>
  <text x="670" y="137" text-anchor="middle" font-size="8.3" fill="#047857">Bitmask Pre-Filter · DBSF/RRF · Greedy MMR</text>
</svg>
</div>

<h3>Retrieval Core Components Used (Explicit Declaration)</h3>
<table>
  <thead>
    <tr>
      <th style="width:22%;">Subsystem</th>
      <th style="width:33%;">Open-Source Library / Model</th>
      <th>Role &amp; Engineering Rationale</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>Vision-Language Encoder</strong></td>
      <td><code>open_clip_torch</code> — <strong>ViT-B-16-SigLIP</strong> (<code>webli</code>, 768-D, local) &amp; <strong>ViT-SO400M-14-SigLIP-384</strong> (<code>webli</code>, 1152-D, Kaggle FP16)</td>
      <td>Shared unit-hypersphere embedding space for text, photos, and sketches. Sigmoid pairwise pretraining gives superior zero-shot alignment and fine patch detail (729 tokens/image at 384px).</td>
    </tr>
    <tr>
      <td><strong>Vector &amp; Hybrid Store</strong></td>
      <td><strong>Embedded Qdrant</strong> (<code>qdrant-client</code> Local Mode) + <strong>GPU/BLAS Hot-Cache</strong></td>
      <td>Persists <code>photo</code>, <code>edge</code>, and sparse <code>bm25</code> (<code>Modifier.IDF</code>) vectors on disk with zero Docker dependency. Startup hydration into FP16 CUDA / NumPy BLAS cuts 25k search from 696 ms to <strong>&lt; 4 ms</strong>.</td>
    </tr>
    <tr>
      <td><strong>Sketch &amp; Edge Proxy</strong></td>
      <td><code>opencv-python-headless</code> + <code>perfect-freehand</code></td>
      <td>Crops ink bounding box, applies adaptive stroke dilation so thin lines survive ViT patching, and extracts offline Canny contour proxies for Dual-Edge SBIR (zero extra neural model RAM).</td>
    </tr>
    <tr>
      <td><strong>CIR &amp; Negation Math</strong></td>
      <td>Custom NumPy <strong>SLERP</strong> + <strong>Orthogonal Rejection</strong> + optional <code>Qwen/Qwen2.5-VL-3B-Instruct</code></td>
      <td>Geodesic interpolation on S<sup>D-1</sup> for visual+text composition, Gram-Schmidt subspace removal for linguistic negation, and optional VLM rewriting on Kaggle <code>cuda:1</code> for Vietnamese/complex prompts.</td>
    </tr>
  </tbody>
</table>

<div class="formula">
  SLERP(v<sub>vis</sub>, v<sub>txt</sub>; &alpha;) = [sin(&alpha;&Omega;) / sin(&Omega;)] v<sub>vis</sub> + [sin((1&minus;&alpha;)&Omega;) / sin(&Omega;)] v<sub>txt</sub><br/>
  q<sub>&perp;</sub> = norm(q &minus; &gamma; max(0, q&middot;v<sub>neg</sub>) v<sub>neg</sub> &minus; &beta; v<sub>neg</sub>)
</div>

<h2>3. Empirical Evaluation &amp; Performance Benchmarks</h2>
<p>
  We evaluated retrieval quality via <code>scripts/evaluate_retrieval.py</code> on a 10-topic real Creative Commons dataset (Openverse, <code>N=100</code>, <code>ViT-B-16-SigLIP</code>)
  and measured end-to-end production serving latency on <strong>25,000 Flickr30k images</strong> (Kaggle <code>2&times;T4</code>, <code>ViT-SO400M-14-SigLIP-384</code>).
</p>

<div class="grid-2">
  <div>
    <h3>Ablation Quality (Local <code>ViT-B-16-SigLIP</code>, N=100)</h3>
    <table>
      <thead>
        <tr><th>Configuration</th><th class="num">R@1</th><th class="num">R@5</th><th class="num">mAP@10</th></tr>
      </thead>
      <tbody>
        <tr><td>Text · Dense-only</td><td class="num">0.683</td><td class="num">0.900</td><td class="num">0.779</td></tr>
        <tr><td>Text · Hybrid RRF</td><td class="num">0.833</td><td class="num">0.983</td><td class="num">0.903</td></tr>
        <tr><td class="hl">Text · Hybrid DBSF</td><td class="num hl">0.900</td><td class="num hl">1.000</td><td class="num hl">0.932</td></tr>
        <tr><td>SBIR · Photo-only</td><td class="num">0.200</td><td class="num">0.550</td><td class="num">0.348</td></tr>
        <tr><td class="hl">SBIR · Dual Photo+Edge</td><td class="num hl">0.500</td><td class="num hl">0.900</td><td class="num hl">0.689</td></tr>
      </tbody>
    </table>
  </div>
  <div>
    <h3>Production Latency (Kaggle 2&times;T4, N=25,000)</h3>
    <table>
      <thead>
        <tr><th>Query Type</th><th class="num">Encode</th><th class="num">Rank</th><th class="num">Total</th></tr>
      </thead>
      <tbody>
        <tr><td>Browse + Facet Filter</td><td class="num">0.0 ms</td><td class="num">4.7 ms</td><td class="num hl">4.8 ms</td></tr>
        <tr><td>New Hybrid Text (DBSF)</td><td class="num">17.2 ms</td><td class="num">1.6 ms</td><td class="num hl">18.9 ms</td></tr>
        <tr><td>Cached Text + MMR (0.75)</td><td class="num">0.3 ms</td><td class="num">3.1 ms</td><td class="num hl">3.5 ms</td></tr>
        <tr><td>Freehand Sketch (Dual-Edge)</td><td class="num">~90 ms</td><td class="num">2.3 ms</td><td class="num hl">~92 ms</td></tr>
        <tr><td>Image Similar / Recommend</td><td class="num">0.0 ms</td><td class="num">1.5 ms</td><td class="num hl">1.5 ms</td></tr>
      </tbody>
    </table>
  </div>
</div>

<div class="callout">
  <strong>Key Engineering Findings:</strong> (1) Adding Qdrant Hybrid <strong>DBSF</strong> boosted Text <code>R@1</code> by <strong>+21.7%</strong> over dense-only search; (2) Dual <strong>Photo + Canny Edge</strong> indexing nearly doubled SBIR <code>mAP@10</code> (<code>0.348 &rarr; 0.689</code>) with zero extra neural model weights; (3) Adding the FP16 GPU/BLAS Hot-Cache + VLM LRU Cache cut 25k search latency from <code>696 ms</code> (Python SQLite local Qdrant) to <strong><code>&lt; 4 ms</code></strong>.
</div>

<h2>4. Setup &amp; Usage Instructions</h2>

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
  <li>Run <code>notebooks/01_kaggle_build_qdrant_index.ipynb</code> on Kaggle (<code>GPU T4 x2</code>) to build the <code>ViT-SO400M-14-SigLIP-384</code> multi-vector Qdrant bundle, then run <code>notebooks/02_kaggle_prism_server.ipynb</code> to expose a Cloudflare Quick Tunnel URL.</li>
  <li>On <code>http://127.0.0.1:5173</code>, click <strong>Local API</strong> (top-right) &rarr; paste the <code>https://*.trycloudflare.com</code> URL &rarr; click <strong>Apply Endpoint</strong>.</li>
</ul>

<h3>How to Use the Interface (Interactive Workflow)</h3>
<ul>
  <li><strong>Text &amp; Negation:</strong> Type natural prompts (e.g., <code>sunny ocean beach without people -crowd</code>) or fill <em>Exclude Concept</em>; toggle <strong>Result Diversity (MMR)</strong> to eliminate near-duplicate clusters.</li>
  <li><strong>Freehand Sketch:</strong> Switch to <strong>Sketch</strong>, draw using multi-color tapered ink (Undo/Clear supported); results update automatically after each stroke via Dual Photo+Edge SBIR.</li>
  <li><strong>Image &amp; Composed Search (CIR):</strong> Switch to <strong>Image</strong> to click a 1-click dataset sample (<em>Pick from Dataset</em>), drag-and-drop any image onto the page, or click <strong>Modify</strong> on any result card. Add modification text, adjust the <strong>SLERP (&alpha;)</strong> slider, or enable <strong>VLM Rewrite</strong> for Vietnamese/complex edits.</li>
  <li><strong>Browse &amp; Refine:</strong> Filter by Dominant Color or Orientation, inspect full resolution &amp; palettes in the <strong>Lightbox</strong> (<code>&larr; / &rarr; / Esc</code>), paginate with <strong>Load More</strong>, and click <strong>👍 / 👎</strong> for live relevance feedback.</li>
</ul>

<h2>5. Disclosure of AI Tools Used</h2>
<p>
  In accordance with course policy, AI development tools were used during implementation as transparently documented below:
</p>

<table>
  <thead>
    <tr>
      <th style="width:22%;">AI Tool Used</th>
      <th style="width:42%;">Purpose in Development</th>
      <th>Human Verification &amp; Ownership</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>Google Antigravity</strong><br/>(AI Coding Assistant)</td>
      <td>
        Scaffolded the FastAPI + React/Vite/TypeScript monorepo, typed Pydantic/TS schemas, Embedded Qdrant + GPU Hot-Cache wrapper, OpenCV sketch/edge preprocessing, Playwright demo recorder, unit/API test suite (<code>10/10</code> pytest), and report formatting.
      </td>
      <td>
        Selected multimodal SOTA design decisions (<code>docs/DECISION_LOG.md</code>), curated datasets &amp; executed 25k Kaggle <code>2&times;T4</code> indexing/hosting, audited mathematical formulations (SLERP, Orthogonal Rejection, DBSF, MMR), and verified live retrieval quality &amp; video output.
      </td>
    </tr>
  </tbody>
</table>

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
            margin={"top": "12mm", "right": "12mm", "bottom": "12mm", "left": "12mm"},
        )
        browser.close()

    size_kb = REPORT_PDF.stat().st_size / 1024
    print(f"[report] Generated {REPORT_PDF} ({size_kb:.1f} KiB)")


if __name__ == "__main__":
    main()
