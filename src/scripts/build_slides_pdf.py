#!/usr/bin/env python3
"""Render bright 16:9 presentation slide deck (`report/PrismSearch_Slides_24125010.pdf`) via Playwright."""

from __future__ import annotations

import base64
import subprocess
from pathlib import Path

import imageio_ffmpeg
from playwright.sync_api import sync_playwright

REPO_ROOT = Path(__file__).resolve().parents[2]
DEMO_MP4 = REPO_ROOT / "demo" / "PrismSearch_demo.mp4"
SLIDES_PDF = REPO_ROOT / "report" / "PrismSearch_Slides_24125010.pdf"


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


def build_slides_html(img_browse: str, img_bike: str, img_sail: str, img_cir: str) -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>PrismSearch Presentation Slides — 24125010</title>
<style>
  @page {{
    size: 1280px 720px;
    margin: 0;
  }}
  * {{ box-sizing: border-box; }}
  html, body {{
    margin: 0;
    padding: 0;
    background: #ffffff;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Inter, Roboto, Helvetica, Arial, sans-serif;
    color: #0f172a;
  }}
  .slide {{
    width: 1280px;
    height: 720px;
    padding: 42px 54px 36px 54px;
    position: relative;
    overflow: hidden;
    page-break-after: always;
    display: flex;
    flex-direction: column;
    background: linear-gradient(180deg, #ffffff 0%, #f8fafc 100%);
  }}
  .slide:last-child {{ page-break-after: auto; }}

  /* Top Accent Strip */
  .slide::before {{
    content: "";
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 6px;
    background: linear-gradient(90deg, #2563eb 0%, #4f46e5 55%, #0d9488 100%);
  }}

  /* Slide Header & Footer */
  .s-header {{
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    border-bottom: 2px solid #e2e8f0;
    padding-bottom: 12px;
    margin-bottom: 22px;
  }}
  .s-kicker {{
    font-size: 11pt;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #2563eb;
    margin-bottom: 4px;
  }}
  .s-title {{
    font-size: 24pt;
    font-weight: 800;
    color: #0f172a;
    margin: 0;
    letter-spacing: -0.02em;
  }}
  .s-tag {{
    font-size: 10.5pt;
    font-weight: 600;
    color: #475569;
    background: #eff6ff;
    border: 1px solid #bfdbfe;
    padding: 5px 12px;
    border-radius: 999px;
    white-space: nowrap;
  }}
  .s-body {{
    flex: 1;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}
  .s-footer {{
    margin-top: 14px;
    padding-top: 8px;
    border-top: 1px solid #e2e8f0;
    display: flex;
    justify-content: space-between;
    font-size: 9.5pt;
    color: #64748b;
  }}

  /* Title Slide */
  .cover {{
    background: radial-gradient(circle at 88% 18%, #dbeafe 0%, #eef2ff 36%, #ffffff 78%);
    justify-content: center;
  }}
  .cover-pill {{
    display: inline-block;
    width: fit-content;
    font-size: 11.5pt;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #1d4ed8;
    background: #dbeafe;
    border: 1px solid #93c5fd;
    padding: 6px 16px;
    border-radius: 999px;
    margin-bottom: 20px;
  }}
  .cover h1 {{
    font-size: 40pt;
    line-height: 1.12;
    font-weight: 800;
    color: #0f172a;
    margin: 0 0 14px 0;
    letter-spacing: -0.03em;
  }}
  .cover .sub {{
    font-size: 16pt;
    line-height: 1.45;
    color: #334155;
    max-width: 960px;
    margin: 0 0 28px 0;
  }}
  .cover-chips {{
    display: flex;
    gap: 12px;
    flex-wrap: wrap;
    margin-bottom: 34px;
  }}
  .chip {{
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-left: 4px solid #2563eb;
    border-radius: 10px;
    padding: 10px 16px;
    font-size: 11.5pt;
    font-weight: 600;
    color: #1e293b;
    box-shadow: 0 2px 6px rgba(15, 23, 42, 0.05);
  }}
  .chip.teal {{ border-left-color: #0d9488; }}
  .chip.indigo {{ border-left-color: #4f46e5; }}
  .chip.amber {{ border-left-color: #d97706; }}
  .cover-meta {{
    display: flex;
    gap: 36px;
    padding-top: 18px;
    border-top: 1.5px solid #cbd5e1;
    font-size: 12pt;
    color: #334155;
  }}
  .cover-meta strong {{ color: #0f172a; }}

  /* Grids & Cards */
  .g2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 22px; }}
  .g3 {{ display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 18px; }}
  .g4 {{ display: grid; grid-template-columns: 1fr 1fr 1fr 1fr; gap: 16px; }}
  .g2-wide {{ display: grid; grid-template-columns: 1.15fr 0.85fr; gap: 22px; }}

  .card {{
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 12px;
    padding: 18px 20px;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
  }}
  .card.blue {{ border-top: 4px solid #2563eb; background: #fbfdff; }}
  .card.teal {{ border-top: 4px solid #0d9488; background: #f8fefe; }}
  .card.indigo {{ border-top: 4px solid #4f46e5; background: #fcfcff; }}
  .card.amber {{ border-top: 4px solid #d97706; background: #fffdf7; }}
  .card.rose {{ border-top: 4px solid #e11d48; background: #fffafa; }}

  .card h3 {{
    margin: 0 0 8px 0;
    font-size: 14pt;
    color: #0f172a;
  }}
  .card p, .card li {{
    font-size: 11.4pt;
    line-height: 1.46;
    color: #334155;
  }}
  .card ul {{
    margin: 6px 0 0 0;
    padding-left: 20px;
  }}
  .card li {{ margin-bottom: 5px; }}

  /* KPI Highlight Boxes */
  .kpi {{
    background: #eff6ff;
    border: 1px solid #bfdbfe;
    border-radius: 12px;
    padding: 14px 16px;
    text-align: center;
  }}
  .kpi.teal {{ background: #f0fdfa; border-color: #99f6e4; }}
  .kpi.amber {{ background: #fffbeb; border-color: #fde68a; }}
  .kpi .val {{
    font-size: 26pt;
    font-weight: 800;
    color: #1d4ed8;
    line-height: 1.1;
  }}
  .kpi.teal .val {{ color: #0f766e; }}
  .kpi.amber .val {{ color: #b45309; }}
  .kpi .lbl {{
    font-size: 10.5pt;
    font-weight: 600;
    color: #334155;
    margin-top: 4px;
  }}

  /* Formulas & Code */
  .eq {{
    background: #f0f9ff;
    border: 1px solid #bae6fd;
    border-left: 4px solid #2563eb;
    border-radius: 8px;
    padding: 10px 16px;
    text-align: center;
    font-family: Georgia, "Times New Roman", serif;
    font-style: italic;
    font-size: 13pt;
    color: #0f172a;
    margin: 8px 0;
  }}
  code {{
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    font-size: 10.2pt;
    background: #f1f5f9;
    border: 1px solid #e2e8f0;
    padding: 1px 6px;
    border-radius: 4px;
    color: #0f172a;
  }}
  pre {{
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-left: 4px solid #2563eb;
    border-radius: 10px;
    padding: 12px 16px;
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    font-size: 10.2pt;
    line-height: 1.48;
    color: #0f172a;
    margin: 6px 0;
  }}

  /* Tables */
  table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 11pt;
    background: #ffffff;
  }}
  th, td {{
    border: 1px solid #cbd5e1;
    padding: 7px 10px;
    text-align: left;
  }}
  th {{
    background: #eff6ff;
    color: #1e3a8a;
    font-weight: 700;
  }}
  tr:nth-child(even) td {{ background: #f8fafc; }}
  .num {{ text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }}
  .hl {{ font-weight: 700; color: #1d4ed8; }}

  /* Screenshot Cards */
  .shot {{
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 12px;
    overflow: hidden;
    box-shadow: 0 3px 10px rgba(15, 23, 42, 0.07);
    display: flex;
    flex-direction: column;
  }}
  .shot img {{
    width: 100%;
    display: block;
    border-bottom: 1px solid #e2e8f0;
  }}
  .shot-cap {{
    padding: 10px 14px;
    font-size: 10.5pt;
    line-height: 1.4;
    color: #334155;
    background: #f8fafc;
    flex: 1;
  }}
  .shot-cap strong {{ color: #0f172a; }}
  .callout-bar {{
    background: #eff6ff;
    border: 1px solid #bfdbfe;
    border-left: 5px solid #2563eb;
    border-radius: 8px;
    padding: 11px 16px;
    font-size: 11pt;
    color: #1e293b;
  }}
</style>
</head>
<body>

<!-- SLIDE 1: COVER -->
<section class="slide cover">
  <div class="cover-pill">CS419 Information Retrieval &middot; Final Project Presentation</div>
  <h1>PrismSearch:<br/>Interactive Multimodal Image Retrieval</h1>
  <p class="sub">
    Bridging Hybrid Dense&ndash;Sparse Ranking, Zero-Shot Dual-Edge Sketch Search, Composed Query Composition (SLERP + Opt-in VLM), Orthogonal Negation, and Real-Time Diversification across 25,000 Flickr30k Images.
  </p>
  <div class="cover-chips">
    <div class="chip">Hybrid DBSF (SigLIP + BM25 IDF)</div>
    <div class="chip teal">Dual-Edge Sketch SBIR (0 MB extra)</div>
    <div class="chip indigo">Geodesic SLERP + Orthogonal Negation</div>
    <div class="chip amber">Opt-in Qwen2.5-VL-3B &middot; &lt; 4 ms Rank</div>
  </div>
  <div class="cover-meta">
    <span><strong>Student:</strong> Cao Quang Hung</span>
    <span><strong>Student ID:</strong> 24125010</span>
    <span><strong>Institution:</strong> HCMUS &mdash; CS419</span>
    <span><strong>Code:</strong> github.com/caoquanghung/PrismSearch</span>
  </div>
</section>

<!-- SLIDE 2: PROBLEM & MOTIVATION -->
<section class="slide">
  <div class="s-header">
    <div>
      <div class="s-kicker">01 &middot; Motivation</div>
      <h2 class="s-title">Why Naive CLIP + Vector DBs Fail in Interactive Search</h2>
    </div>
    <span class="s-tag">5 Core Bottlenecks Solved</span>
  </div>
  <div class="s-body">
    <div class="g2">
      <div class="card rose">
        <h3>1. Lexical Blindness (Dense-Only)</h3>
        <ul>
          <li>Contrastive VLMs capture aesthetics but miss rare nouns, exact tags, and specific object keywords.</li>
          <li><strong>Our Fix:</strong> Qdrant Hybrid <strong>DBSF</strong> fusing SigLIP cosine scores with sparse BM25 (<code>Modifier.IDF</code>) &rarr; <strong>+21.7% R@1</strong>.</li>
        </ul>
      </div>
      <div class="card amber">
        <h3>2. Sketch&ndash;Photo Domain &amp; Stroke Gap</h3>
        <ul>
          <li>Raw thin doodles vanish after 224/384px ViT resize and mismatch textured RGB photos.</li>
          <li><strong>Our Fix:</strong> OpenCV BBox Crop + Adaptive Dilation + Offline Canny <code>edge</code> proxy &rarr; <strong>~2&times; SBIR mAP@10</strong>.</li>
        </ul>
      </div>
      <div class="card indigo">
        <h3>3. Negation "Bag-of-Concepts" Collapse</h3>
        <ul>
          <li>Typing <code>"forest without snow"</code> activates the <code>snow</code> token and ranks <em>snowy</em> forests higher!</li>
          <li><strong>Our Fix:</strong> Regex Negation Parser + <strong>Gram-Schmidt Orthogonal Rejection</strong> enforcing <code>q<sub>&perp;</sub>&middot;v<sub>neg</sub> &le; 0</code>.</li>
        </ul>
      </div>
      <div class="card teal">
        <h3>4. Kaggle Docker Ban &amp; SQLite Bottleneck</h3>
        <ul>
          <li>Docker engines (Marqo/Weaviate) cannot run on Kaggle; Qdrant Local SQLite takes <strong>696 ms</strong> on 25k items.</li>
          <li><strong>Our Fix:</strong> Embedded Qdrant source-of-truth + <strong>FP16 GPU/BLAS Hot-Cache</strong> &rarr; <strong>1.5&ndash;3.5 ms rank</strong>.</li>
        </ul>
      </div>
    </div>
    <div class="callout-bar">
      <strong>Core Design Goal:</strong> Deliver SOTA interactive accuracy on Kaggle <code>2&times;T4</code> (25k images) while preserving zero-Docker, 2-command offline reproducibility on any grading laptop (<code>PRISM_PROFILE=local</code>).
    </div>
  </div>
  <div class="s-footer"><span>PrismSearch &mdash; Cao Quang Hung (24125010)</span><span>Slide 2 / 10</span></div>
</section>

<!-- SLIDE 3: ARCHITECTURE -->
<section class="slide">
  <div class="s-header">
    <div>
      <div class="s-kicker">02 &middot; Architecture</div>
      <h2 class="s-title">Dual-Profile Decoupled Architecture (Zero Docker)</h2>
    </div>
    <span class="s-tag">local | kaggle</span>
  </div>
  <div class="s-body">
    <div class="card" style="padding:14px;">
      <svg viewBox="0 0 920 205" width="100%" xmlns="http://www.w3.org/2000/svg" style="font-family: Inter, -apple-system, sans-serif;">
        <defs>
          <marker id="arr2" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#2563eb"/>
          </marker>
        </defs>
        <rect x="8" y="12" width="205" height="180" rx="10" fill="#eff6ff" stroke="#3b82f6" stroke-width="1.8"/>
        <text x="110" y="36" text-anchor="middle" font-size="13" font-weight="700" fill="#1e3a8a">React 19 + Vite + TS</text>
        <rect x="22" y="50" width="177" height="32" rx="6" fill="#fff" stroke="#93c5fd"/>
        <text x="110" y="70" text-anchor="middle" font-size="11" fill="#1e293b">Text / Negation / SLERP &alpha;</text>
        <rect x="22" y="90" width="177" height="32" rx="6" fill="#fff" stroke="#93c5fd"/>
        <text x="110" y="110" text-anchor="middle" font-size="11" fill="#1e293b">perfect-freehand SketchPad</text>
        <rect x="22" y="130" width="177" height="48" rx="6" fill="#fff" stroke="#93c5fd"/>
        <text x="110" y="150" text-anchor="middle" font-size="11" fill="#1e293b">Dataset Picker &middot; Drag-Drop</text>
        <text x="110" y="167" text-anchor="middle" font-size="10.5" font-weight="600" fill="#2563eb">MMR &middot; Lightbox &middot; 👍/👎</text>

        <line x1="213" y1="102" x2="250" y2="102" stroke="#2563eb" stroke-width="2.2" marker-end="url(#arr2)"/>

        <rect x="253" y="12" width="320" height="180" rx="10" fill="#f8fafc" stroke="#64748b" stroke-width="1.8"/>
        <text x="413" y="36" text-anchor="middle" font-size="13" font-weight="700" fill="#0f172a">FastAPI RetrievalService</text>
        <rect x="267" y="50" width="140" height="52" rx="6" fill="#fff" stroke="#cbd5e1"/>
        <text x="337" y="71" text-anchor="middle" font-size="11" font-weight="600" fill="#0f172a">Negation Parser</text>
        <text x="337" y="88" text-anchor="middle" font-size="10" fill="#475569">+ SHA-256 LRU Cache</text>
        <rect x="417" y="50" width="142" height="52" rx="6" fill="#fffbeb" stroke="#f59e0b"/>
        <text x="488" y="71" text-anchor="middle" font-size="11" font-weight="600" fill="#92400e">Qwen2.5-VL-3B</text>
        <text x="488" y="88" text-anchor="middle" font-size="10" fill="#b45309">Opt-in CIR (cuda:1)</text>
        <rect x="267" y="112" width="292" height="66" rx="6" fill="#eef2ff" stroke="#6366f1"/>
        <text x="413" y="133" text-anchor="middle" font-size="11.5" font-weight="700" fill="#1e3a8a">OpenCV + OpenCLIP SigLIP</text>
        <text x="413" y="151" text-anchor="middle" font-size="10.2" fill="#3730a3">Local: ViT-B-16 (768-D) | Kaggle: SO400M (1152-D)</text>
        <text x="413" y="167" text-anchor="middle" font-size="10.2" fill="#3730a3">SLERP &middot; Gram-Schmidt &middot; Rocchio Shift</text>

        <line x1="573" y1="102" x2="610" y2="102" stroke="#2563eb" stroke-width="2.2" marker-end="url(#arr2)"/>

        <rect x="613" y="12" width="299" height="180" rx="10" fill="#f0fdf4" stroke="#10b981" stroke-width="1.8"/>
        <text x="762" y="36" text-anchor="middle" font-size="13" font-weight="700" fill="#065f46">Qdrant + FP16 Hot-Cache</text>
        <rect x="627" y="50" width="271" height="62" rx="6" fill="#fff" stroke="#6ee7b7"/>
        <text x="762" y="70" text-anchor="middle" font-size="11" font-weight="600" fill="#064e3b">Embedded Qdrant (3 Named Vectors)</text>
        <text x="762" y="88" text-anchor="middle" font-size="10" fill="#047857">photo (Cosine) &middot; edge (Canny) &middot; bm25 (IDF)</text>
        <text x="762" y="103" text-anchor="middle" font-size="9.8" fill="#047857">Payloads: color, orientation, category, tags</text>
        <rect x="627" y="122" width="271" height="56" rx="6" fill="#fff" stroke="#6ee7b7"/>
        <text x="762" y="143" text-anchor="middle" font-size="11" font-weight="600" fill="#064e3b">_HotInMemoryIndex (&lt; 4 ms)</text>
        <text x="762" y="161" text-anchor="middle" font-size="10" fill="#047857">Bitmask Pre-Filter &middot; DBSF/RRF &middot; Greedy MMR</text>
      </svg>
    </div>
    <div class="g2">
      <div class="card blue">
        <h3>Profile A: <code>local</code> (Offline Grader Mode)</h3>
        <ul>
          <li><strong>Encoder:</strong> <code>ViT-B-16-SigLIP</code> (768-D, 224px, ~600 MB RAM) + auto <code>MPS&rarr;CPU</code> safety fallback.</li>
          <li><strong>Purpose:</strong> Guaranteed offline reproducibility from <code>24125010.zip</code> without GPUs or Docker.</li>
        </ul>
      </div>
      <div class="card teal">
        <h3>Profile B: <code>kaggle</code> (<code>2&times;T4</code> SOTA Demo Mode)</h3>
        <ul>
          <li><strong>GPUs:</strong> <code>cuda:0</code> runs <code>ViT-SO400M-14-SigLIP-384</code> (1152-D, 729 tokens) + FP16 matrix; <code>cuda:1</code> runs optional <code>Qwen2.5-VL-3B</code>.</li>
          <li><strong>Scale &amp; Transport:</strong> 25,000 Flickr30k images served via Cloudflare HTTPS Quick Tunnel + 25 KB WebP thumbnails.</li>
        </ul>
      </div>
    </div>
  </div>
  <div class="s-footer"><span>PrismSearch &mdash; Cao Quang Hung (24125010)</span><span>Slide 3 / 10</span></div>
</section>

<!-- SLIDE 4: METHOD I -->
<section class="slide">
  <div class="s-header">
    <div>
      <div class="s-kicker">03 &middot; Retrieval Core I</div>
      <h2 class="s-title">SigLIP Backbone, Embedded Qdrant Hot-Cache &amp; DBSF Fusion</h2>
    </div>
    <span class="s-tag">Representation + Storage + Ranking</span>
  </div>
  <div class="s-body">
    <div class="g3">
      <div class="card blue">
        <h3>Why SigLIP over CLIP?</h3>
        <ul>
          <li>Replaces batch-coupled softmax InfoNCE with <strong>pairwise sigmoid loss</strong> &rarr; sharper zero-shot alignment.</li>
          <li><code>SO400M-384</code> outputs <strong>729 patch tokens</strong> (vs. 49 in ViT-B/32) &rarr; captures small objects &amp; sketch contours.</li>
        </ul>
      </div>
      <div class="card teal">
        <h3>Why Qdrant + Hot-Cache?</h3>
        <ul>
          <li>Embedded Qdrant persists <code>photo</code>, <code>edge</code>, and sparse <code>bm25</code> vectors natively with zero Docker.</li>
          <li>Startup hydration into <code>cuda:0</code> FP16 (only <strong>57.6 MB</strong> for 25k!) cuts rank time from <strong>696 ms &rarr; 1.5&ndash;3.5 ms</strong>.</li>
        </ul>
      </div>
      <div class="card indigo">
        <h3>Why DBSF + Pre-Filter?</h3>
        <ul>
          <li>Rank-only RRF discards score margins; DBSF preserves z-score confidence (+21.7% R@1 vs dense-only).</li>
          <li>Bitmask pre-filtering guarantees exact top-<em>K</em> counts even for rare facet filters.</li>
        </ul>
      </div>
    </div>
    <div class="card">
      <div style="font-weight:700; font-size:12pt; color:#1e3a8a; margin-bottom:4px;">Distribution-Based Score Fusion (DBSF) + Sparse BM25 IDF</div>
      <div class="eq">
        s&#770;<sub>m</sub>(d) = clip(&thinsp;[ s<sub>m</sub>(d) &minus; (&mu;<sub>m</sub> &minus; 3&sigma;<sub>m</sub>) ] / (6&sigma;<sub>m</sub>),&thinsp; 0,&thinsp; 1&thinsp;), &nbsp;&nbsp;&nbsp;&nbsp;
        S<sub>DBSF</sub>(d) = w<sub>dense</sub> &middot; s&#770;<sub>dense</sub>(d) + w<sub>bm25</sub> &middot; s&#770;<sub>bm25</sub>(d)
      </div>
      <div style="font-size:10.8pt; color:#334155; margin-top:6px;">
        Captions, categories, and tags are hashed into a deterministic 2<sup>20</sup> BLAKE2b sparse index using <code>Modifier.IDF</code>; degenerate single-hit BM25 matches (&sigma; &approx; 0) receive a calibrated <code>0.75</code> boost.
      </div>
    </div>
  </div>
  <div class="s-footer"><span>PrismSearch &mdash; Cao Quang Hung (24125010)</span><span>Slide 4 / 10</span></div>
</section>

<!-- SLIDE 5: METHOD II -->
<section class="slide">
  <div class="s-header">
    <div>
      <div class="s-kicker">04 &middot; Retrieval Core II</div>
      <h2 class="s-title">Zero-Shot Dual-Edge Sketch Retrieval (SBIR)</h2>
    </div>
    <span class="s-tag">0 MB Extra Neural Weights</span>
  </div>
  <div class="s-body">
    <div class="g2-wide">
      <div style="display:flex; flex-direction:column; gap:16px;">
        <div class="card indigo">
          <h3>4-Step Zero-Shot Sketch Pipeline</h3>
          <ul>
            <li><strong>1. Smooth Ink Capture:</strong> <code>perfect-freehand</code> captures pressure-tapered strokes on Canvas &amp; exports compact PNG.</li>
            <li><strong>2. Bounding-Box Auto-Crop:</strong> <code>opencv-python-headless</code> trims blank borders so small doodles fill the receptive field.</li>
            <li><strong>3. Adaptive Morphological Dilation:</strong> Proportionally thickens thin lines so strokes survive 224/384px ViT patching.</li>
            <li><strong>4. Offline Dual <code>edge</code> Proxy:</strong> Photos are indexed via median-anchored <strong>Canny contours</strong> using the <em>same</em> SigLIP backbone.</li>
          </ul>
        </div>
        <div class="eq" style="margin:0;">
          S<sub>SBIR</sub>(q, d) = 0.45 &middot; cos(q, v<sub>d</sub><sup>photo</sup>) + 0.55 &middot; cos(q, v<sub>d</sub><sup>edge</sup>)
        </div>
        <div class="callout-bar">
          <strong>Why this design?</strong> Avoids training/loading a separate 500+ MB SBIR CNN while bridging texture mismatch &mdash; boosting SBIR <code>mAP@10</code> from <strong>0.348 &rarr; 0.689</strong> (~2&times;).
        </div>
      </div>
      <div class="shot">
        <img src="{img_bike}" alt="Bicycle Sketch SBIR" />
        <div class="shot-cap">
          <strong>Live Demo (25,000 Flickr30k):</strong> A 5-stroke bicycle sketch retrieves Top-6 bicycle photos in <strong>2.5 ms</strong> cached (~92.8 ms uncached).
        </div>
      </div>
    </div>
  </div>
  <div class="s-footer"><span>PrismSearch &mdash; Cao Quang Hung (24125010)</span><span>Slide 5 / 10</span></div>
</section>

<!-- SLIDE 6: METHOD III -->
<section class="slide">
  <div class="s-header">
    <div>
      <div class="s-kicker">05 &middot; Retrieval Core III</div>
      <h2 class="s-title">Two-Tier Composed Search (SLERP + VLM) &amp; Orthogonal Negation</h2>
    </div>
    <span class="s-tag">Manifold Geometry &amp; Subspace Control</span>
  </div>
  <div class="s-body">
    <div class="g2">
      <div class="card blue">
        <h3>Two-Tier Composed Image Retrieval (CIR)</h3>
        <ul>
          <li><strong>Tier 1 &mdash; Geodesic SLERP (&lt;0.1 ms):</strong> Interpolates along the arc of &Sopf;<sup>D&minus;1</sup> (controlled by interactive <code>&alpha;</code>-slider), avoiding cord length distortion from LERP.</li>
        </ul>
        <div class="eq" style="font-size:11.2pt;">
          SLERP(v<sub>vis</sub>, v<sub>txt</sub>; &alpha;) = [sin(&alpha;&Omega;)/sin(&Omega;)]v<sub>vis</sub> + [sin((1&minus;&alpha;)&Omega;)/sin(&Omega;)]v<sub>txt</sub>
        </div>
        <ul>
          <li><strong>Tier 2 &mdash; Opt-in <code>Qwen2.5-VL-3B</code> (<code>cuda:1</code>):</strong> Visually inspects anchor + Vietnamese/complex edits &rarr; emits clean English target + negatives JSON. Kept <em>opt-in + cached</em> so normal queries stay &lt;20 ms.</li>
        </ul>
      </div>
      <div class="card teal">
        <h3>Gram-Schmidt Orthogonal Negation</h3>
        <ul>
          <li><strong>Auto Parser:</strong> Extracts <code>without X</code>, <code>no X</code>, <code>excluding X</code>, and <code>-keyword</code> plus the UI <em>Exclude Concept</em> field.</li>
          <li><strong>Subspace Projection:</strong> Geometrically removes the forbidden concept direction <code>v<sub>neg</sub></code> (&gamma;=1.0, &beta;<sub>rep</sub>=0.20):</li>
        </ul>
        <div class="eq" style="font-size:11.2pt;">
          q<sub>&perp;</sub> = norm(&thinsp;q &minus; &gamma;&middot;max(0, q&middot;v<sub>neg</sub>)v<sub>neg</sub> &minus; &beta;<sub>rep</sub>v<sub>neg</sub>&thinsp;)
        </div>
        <ul>
          <li><strong>Why?</strong> Enforces <code>q<sub>&perp;</sub>&middot;v<sub>neg</sub> &le; 0</code>, overcoming SigLIP's bag-of-concepts bias while retaining positive scene features.</li>
        </ul>
      </div>
    </div>
    <div class="card" style="padding:12px 18px;">
      <svg viewBox="0 0 900 95" width="100%" xmlns="http://www.w3.org/2000/svg" style="font-family: Inter, sans-serif;">
        <rect x="8" y="8" width="175" height="78" rx="8" fill="#eff6ff" stroke="#3b82f6"/>
        <text x="95" y="40" text-anchor="middle" font-size="12" font-weight="700" fill="#1e3a8a">Anchor Image / Sketch</text>
        <text x="95" y="60" text-anchor="middle" font-size="10.5" fill="#334155">v_vis on S^(D-1)</text>
        <text x="208" y="52" text-anchor="middle" font-size="18" font-weight="800" fill="#475569">+</text>
        <rect x="232" y="8" width="185" height="78" rx="8" fill="#fffbeb" stroke="#f59e0b"/>
        <text x="324" y="40" text-anchor="middle" font-size="12" font-weight="700" fill="#92400e">Edit Text / VLM Rewrite</text>
        <text x="324" y="60" text-anchor="middle" font-size="10.5" fill="#78350f">v_txt + parsed negatives</text>
        <line x1="425" y1="47" x2="462" y2="47" stroke="#2563eb" stroke-width="2.2" marker-end="url(#arr2)"/>
        <rect x="468" y="8" width="180" height="78" rx="8" fill="#eef2ff" stroke="#6366f1"/>
        <text x="558" y="40" text-anchor="middle" font-size="12" font-weight="700" fill="#3730a3">Geodesic SLERP (α)</text>
        <text x="558" y="60" text-anchor="middle" font-size="10.5" fill="#312e81">Unit arc composition</text>
        <line x1="654" y1="47" x2="691" y2="47" stroke="#2563eb" stroke-width="2.2" marker-end="url(#arr2)"/>
        <rect x="697" y="8" width="195" height="78" rx="8" fill="#f0fdf4" stroke="#10b981"/>
        <text x="794" y="40" text-anchor="middle" font-size="12" font-weight="700" fill="#065f46">Orthogonal Rejection</text>
        <text x="794" y="60" text-anchor="middle" font-size="10.5" fill="#047857">Zeroes forbidden axes</text>
      </svg>
    </div>
  </div>
  <div class="s-footer"><span>PrismSearch &mdash; Cao Quang Hung (24125010)</span><span>Slide 6 / 10</span></div>
</section>

<!-- SLIDE 7: METHOD IV -->
<section class="slide">
  <div class="s-header">
    <div>
      <div class="s-kicker">06 &middot; Interactive Loop &amp; Latency Engineering</div>
      <h2 class="s-title">Greedy MMR Diversity, Rocchio Feedback &amp; Multi-Layer Caching</h2>
    </div>
    <span class="s-tag">0 ms Re-encode on Slider Drag</span>
  </div>
  <div class="s-body">
    <div class="g3">
      <div class="card blue">
        <h3>1. Greedy MMR Reranking</h3>
        <ul>
          <li>Over-fetches a <strong>4&times; candidate pool</strong> and runs vectorized Greedy MMR via the user's Diversity slider (<code>&lambda; = 1 &minus; &delta;</code>).</li>
          <li>Eliminates redundant burst shots from Flickr30k in <strong>~1.5 ms</strong>.</li>
        </ul>
      </div>
      <div class="card teal">
        <h3>2. Rocchio Relevance Shift</h3>
        <ul>
          <li>Clicking <strong>👍 / 👎</strong> pulls the query toward liked vectors (<code>w<sub>+</sub>=0.35</code>) and repels disliked ones (<code>w<sub>&minus;</sub>=0.25</code>).</li>
          <li>Enables human-in-the-loop refinement with zero model retraining.</li>
        </ul>
      </div>
      <div class="card amber">
        <h3>3. Dual SHA-256 LRU Caching</h3>
        <ul>
          <li><strong>512</strong> cached text/image embeddings + <strong>256</strong> cached VLM rewrites + <strong>120 ms</strong> UI slider debounce.</li>
          <li>Dragging <code>&alpha;</code>/MMR sliders or switching facets costs <strong>0 ms GPU encode</strong>.</li>
        </ul>
      </div>
    </div>
    <div class="eq">
      d<sup>*</sup> = argmax<sub>d &isin; C &#8726; S</sub> [&thinsp;&lambda; &middot; rel&#770;(d) &minus; (1 &minus; &lambda;) &middot; max<sub>j &isin; S</sub> cos(v<sub>d</sub>, v<sub>j</sub>)&thinsp;]
    </div>
    <div class="callout-bar">
      <strong>Bandwidth Optimization for Remote GPU Tunnels:</strong> Pre-rendered 480px WebP thumbnails (~25 KB) served with <code>Cache-Control: public, max-age=86400</code> ensure fast Cloudflare tunnel browsing alongside lightweight JSON responses (~8 KB).
    </div>
  </div>
  <div class="s-footer"><span>PrismSearch &mdash; Cao Quang Hung (24125010)</span><span>Slide 7 / 10</span></div>
</section>

<!-- SLIDE 8: LIVE SHOWCASE -->
<section class="slide">
  <div class="s-header">
    <div>
      <div class="s-kicker">07 &middot; Live System Showcase</div>
      <h2 class="s-title">Verified Interactive Workflows on 25,000 Flickr30k Images</h2>
    </div>
    <span class="s-tag">Captured from PrismSearch_demo.mp4</span>
  </div>
  <div class="s-body">
    <div class="g3">
      <div class="shot">
        <img src="{img_browse}" alt="Facet Browsing" />
        <div class="shot-cap">
          <strong>1. Facet Browsing + Pagination</strong><br/>
          Dominant color (<code>blue</code>) + orientation pre-filtering across 25,000 Flickr30k images in <strong>4.8 ms</strong>, with smooth <em>Load More</em> pagination.
        </div>
      </div>
      <div class="shot">
        <img src="{img_sail}" alt="Composed Sketch + Text" />
        <div class="shot-cap">
          <strong>2. Composed Sketch + Text (SLERP)</strong><br/>
          Multi-color sailboat sketch + <code>"sunset ocean"</code> (&alpha;=0.55) retrieves golden sunset boat scenes in <strong>3.2 ms</strong> cached.
        </div>
      </div>
      <div class="shot">
        <img src="{img_cir}" alt="Vietnamese VLM CIR" />
        <div class="shot-cap">
          <strong>3. Vietnamese VLM CIR + Negation</strong><br/>
          Day street anchor + Vietnamese edit rewrites to <code>"night city with neon lights, no cars"</code> with <code>orthogonal_neg(2)</code> + 👍/👎 feedback.
        </div>
      </div>
    </div>
    <div class="callout-bar">
      <strong>Additional UI Features Verified:</strong> 1-click <em>Pick from Dataset (Shuffle)</em> in Image tab, global Drag-and-Drop image upload, Lightbox viewer with keyboard navigation (<code>&larr; / &rarr; / Esc</code>), and live <em>Engine Controls</em> ablation drawer (DBSF vs. RRF, SLERP vs. LERP, Edge branch toggle).
    </div>
  </div>
  <div class="s-footer"><span>PrismSearch &mdash; Cao Quang Hung (24125010)</span><span>Slide 8 / 10</span></div>
</section>

<!-- SLIDE 9: EVALUATION -->
<section class="slide">
  <div class="s-header">
    <div>
      <div class="s-kicker">08 &middot; Experiments</div>
      <h2 class="s-title">Quantitative Ablation &amp; Production Serving Benchmarks</h2>
    </div>
    <span class="s-tag">100% Real Measurements</span>
  </div>
  <div class="s-body">
    <div class="g4">
      <div class="kpi"><div class="val">0.932</div><div class="lbl">Hybrid DBSF mAP@10 (+21.7% R@1)</div></div>
      <div class="kpi teal"><div class="val">0.689</div><div class="lbl">Dual-Edge SBIR mAP@10 (~2&times;)</div></div>
      <div class="kpi"><div class="val">1.5&ndash;18.9 ms</div><div class="lbl">25k Server Query Latency</div></div>
      <div class="kpi amber"><div class="val">696 &rarr; 3 ms</div><div class="lbl">Hot-Cache Ranking Speedup</div></div>
    </div>
    <div class="g2">
      <div class="card" style="padding:14px 16px;">
        <h3 style="margin-bottom:8px;">Ablation Quality (Openverse N=100, ViT-B-16)</h3>
        <table>
          <thead><tr><th>Configuration</th><th class="num">R@1</th><th class="num">R@5</th><th class="num">mAP@10</th></tr></thead>
          <tbody>
            <tr><td>Text &middot; Dense-only (60q)</td><td class="num">0.683</td><td class="num">0.900</td><td class="num">0.779</td></tr>
            <tr><td>Text &middot; Hybrid RRF (60q)</td><td class="num">0.833</td><td class="num">0.983</td><td class="num">0.903</td></tr>
            <tr><td class="hl">Text &middot; Hybrid DBSF (60q)</td><td class="num hl">0.900</td><td class="num hl">1.000</td><td class="num hl">0.932</td></tr>
            <tr><td>SBIR &middot; Photo-only (20q)</td><td class="num">0.200</td><td class="num">0.550</td><td class="num">0.348</td></tr>
            <tr><td class="hl">SBIR &middot; Dual Photo+Edge (20q)</td><td class="num hl">0.500</td><td class="num hl">0.900</td><td class="num hl">0.689</td></tr>
          </tbody>
        </table>
      </div>
      <div class="card" style="padding:14px 16px;">
        <h3 style="margin-bottom:8px;">Server Latency (Flickr30k N=25,000, Kaggle 2&times;T4)</h3>
        <table>
          <thead><tr><th>Query Workload</th><th class="num">Encode</th><th class="num">Rank</th><th class="num">Total</th></tr></thead>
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
    <div class="callout-bar" style="font-size:10pt;">
      <strong>Measurement Protocol &amp; Honesty Note:</strong> Ablation probes use automated title self-retrieval (60q) and Canny-contour proxies (20q) rather than human-annotated splits. Latency values measure <em>server-side compute</em> post-warmup (excluding tunnel RTT); Dual-Edge encode (~90 ms*) is derived from 92.8 ms uncached total minus 2.3 ms rank.
    </div>
  </div>
  <div class="s-footer"><span>PrismSearch &mdash; Cao Quang Hung (24125010)</span><span>Slide 9 / 10</span></div>
</section>

<!-- SLIDE 10: SETUP & DISCLOSURES -->
<section class="slide">
  <div class="s-header">
    <div>
      <div class="s-kicker">09 &middot; Reproducibility &amp; Declarations</div>
      <h2 class="s-title">Quick Setup, Retrieval Core &amp; AI Tools Disclosure</h2>
    </div>
    <span class="s-tag">CS419 Rubric Checklist [x]</span>
  </div>
  <div class="s-body">
    <pre>cd src &amp;&amp; make setup                                # Install Python 3.12 env + React deps (zero Docker)
make seed &amp;&amp; make index-mock                       # Option A: Instant 0-MB smoke test
make setup-ml &amp;&amp; make dataset-local &amp;&amp; make index  # Option B: Full ViT-B-16-SigLIP + 160 Openverse photos
make backend  &amp;  make frontend                     # Run FastAPI (:8000) + React (:5173) | make test -> 10/10 pass</pre>
    <div class="g2">
      <div class="card blue">
        <h3>Open-Source Retrieval Core Used</h3>
        <ul>
          <li><code>open_clip_torch</code>: <code>ViT-B-16-SigLIP</code> (local 768-D) &amp; <code>ViT-SO400M-14-SigLIP-384</code> (Kaggle 1152-D FP16).</li>
          <li><code>qdrant-client</code> (Embedded Local Mode): 3 named vectors (<code>photo</code>, <code>edge</code>, sparse <code>bm25</code> IDF) + FP16 GPU/BLAS Hot-Cache.</li>
          <li><code>opencv-python-headless</code> &amp; <code>perfect-freehand</code>: Ink crop, adaptive dilation &amp; Canny edge contours.</li>
          <li><code>transformers</code>: Opt-in <code>Qwen/Qwen2.5-VL-3B-Instruct</code> rewriter (<code>cuda:1</code>).</li>
          <li>Custom NumPy math: Geodesic SLERP, Gram-Schmidt Negation, Vectorized DBSF/RRF &amp; Greedy MMR.</li>
        </ul>
      </div>
      <div class="card teal">
        <h3>AI Tools Used in Development</h3>
        <ul>
          <li><strong>Tool:</strong> <strong>Google Antigravity</strong> (AI Coding Assistant).</li>
          <li><strong>Purpose:</strong> Monorepo scaffolding (FastAPI + React/TS), typed contracts, Qdrant Hot-Cache &amp; OpenCV helpers, Playwright demo video recorder, <code>10/10</code> pytest suite, and report/slide formatting.</li>
          <li><strong>Human Ownership:</strong> Architecture &amp; SOTA design choices (<code>src/docs/DECISION_LOG.md</code>), Kaggle <code>2&times;T4</code> 25k indexing &amp; live evaluation, mathematical auditing, and final deliverables in <code>24125010.zip</code>.</li>
        </ul>
      </div>
    </div>
  </div>
  <div class="s-footer"><span>PrismSearch &mdash; Cao Quang Hung (24125010)</span><span>Slide 10 / 10</span></div>
</section>

</body>
</html>
"""


def main() -> None:
    if not DEMO_MP4.exists():
        raise SystemExit(f"Demo video not found at {DEMO_MP4}. Run scripts/record_demo.py first.")

    SLIDES_PDF.parent.mkdir(parents=True, exist_ok=True)

    img_browse = extract_frame_data_url("00:00:08")
    img_bike = extract_frame_data_url("00:00:45")
    img_sail = extract_frame_data_url("00:00:56")
    img_cir = extract_frame_data_url("00:01:35")

    html = build_slides_html(img_browse, img_bike, img_sail, img_cir)

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 720})
        page.set_content(html, wait_until="load")
        page.pdf(
            path=str(SLIDES_PDF),
            width="1280px",
            height="720px",
            print_background=True,
            margin={"top": "0px", "right": "0px", "bottom": "0px", "left": "0px"},
            prefer_css_page_size=True,
        )
        browser.close()

    size_kb = SLIDES_PDF.stat().st_size / 1024
    print(f"[slides] Generated presentation slides {SLIDES_PDF} ({size_kb:.1f} KiB)")


if __name__ == "__main__":
    main()
