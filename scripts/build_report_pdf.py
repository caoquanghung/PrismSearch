#!/usr/bin/env python3
"""Render formal academic A4 PDF report (`report/PrismSearch_Report_24125010.pdf`) via Playwright."""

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


def build_html(img_bike: str, img_sailboat: str, img_cir: str) -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>PrismSearch Formal Technical Report — 24125010</title>
<style>
  @page {{
    size: A4;
    margin: 18mm 18mm 18mm 18mm;
    @top-left {{
      content: "CS419 Information Retrieval · Technical Report";
      font-family: Georgia, "Times New Roman", serif;
      font-size: 7.8pt;
      color: #64748b;
    }}
    @top-right {{
      content: "PrismSearch (24125010)";
      font-family: Georgia, "Times New Roman", serif;
      font-size: 7.8pt;
      color: #64748b;
    }}
    @bottom-center {{
      content: "Page " counter(page) " of " counter(pages);
      font-family: Georgia, "Times New Roman", serif;
      font-size: 8.2pt;
      color: #475569;
    }}
  }}
  @page :first {{
    @top-left {{ content: none; }}
    @top-right {{ content: none; }}
  }}
  * {{ box-sizing: border-box; }}
  body {{
    font-family: Georgia, "Liberation Serif", "Times New Roman", Times, serif;
    background: #ffffff;
    color: #111827;
    font-size: 9.7pt;
    line-height: 1.5;
    margin: 0;
    text-align: justify;
    hyphens: auto;
  }}

  /* Formal Academic Title Block */
  .paper-header {{
    text-align: center;
    padding-bottom: 12px;
    margin-bottom: 12px;
    border-bottom: 1.5px solid #0f172a;
  }}
  .course-line {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
    font-size: 8pt;
    font-weight: 600;
    letter-spacing: 0.09em;
    text-transform: uppercase;
    color: #1e3a8a;
    margin-bottom: 6px;
  }}
  .paper-header h1 {{
    font-size: 16.5pt;
    line-height: 1.24;
    font-weight: 700;
    color: #0f172a;
    margin: 0 0 8px 0;
    text-align: center;
  }}
  .author-block {{
    font-size: 9.4pt;
    color: #1f2937;
    line-height: 1.4;
  }}
  .author-block .affil {{
    font-style: italic;
    font-size: 8.8pt;
    color: #4b5563;
  }}
  .author-block .repo {{
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    font-size: 8pt;
    color: #334155;
  }}

  /* Abstract */
  .abstract {{
    background: #f8fafc;
    border-top: 1px solid #cbd5e1;
    border-bottom: 1px solid #cbd5e1;
    padding: 9px 14px;
    margin: 0 0 12px 0;
    font-size: 9.1pt;
    line-height: 1.45;
  }}
  .abstract-title {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
    font-size: 8.6pt;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #1e3a8a;
    margin-bottom: 3px;
  }}
  .keywords {{
    margin-top: 5px;
    font-size: 8.6pt;
    color: #334155;
  }}

  /* Academic Section Headings */
  h2 {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
    font-size: 11.4pt;
    font-weight: 700;
    color: #0f172a;
    border-bottom: 1px solid #94a3b8;
    padding-bottom: 2.5px;
    margin: 14px 0 6px 0;
    page-break-after: avoid;
    text-align: left;
  }}
  h3 {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
    font-size: 9.8pt;
    font-weight: 700;
    color: #1e3a8a;
    margin: 9px 0 3px 0;
    page-break-after: avoid;
    text-align: left;
  }}
  p {{ margin: 0 0 6px 0; }}
  ul, ol {{ margin: 3px 0 7px 0; padding-left: 19px; }}
  li {{ margin-bottom: 2.5px; }}

  /* Numbered Displayed Equations */
  .eq-row {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    background: #fafafa;
    border-left: 2.5px solid #1e3a8a;
    padding: 5px 10px 5px 14px;
    margin: 5px 0 7px 0;
    page-break-inside: avoid;
  }}
  .eq-math {{
    flex: 1;
    text-align: center;
    font-family: Georgia, "Times New Roman", serif;
    font-style: italic;
    font-size: 9.8pt;
    color: #0f172a;
  }}
  .eq-num {{
    font-family: Georgia, "Times New Roman", serif;
    font-size: 9pt;
    color: #334155;
    margin-left: 10px;
    white-space: nowrap;
  }}

  /* Booktabs-style Academic Tables */
  .table-wrap {{
    margin: 7px 0 10px 0;
    page-break-inside: avoid;
  }}
  .caption {{
    font-size: 8.5pt;
    color: #1f2937;
    margin-bottom: 4px;
    text-align: left;
    line-height: 1.38;
  }}
  .caption strong {{ color: #0f172a; }}
  table {{
    width: 100%;
    border-collapse: collapse;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
    font-size: 8.1pt;
    border-top: 1.6px solid #0f172a;
    border-bottom: 1.6px solid #0f172a;
    text-align: left;
  }}
  th {{
    border-bottom: 1px solid #475569;
    background: #f8fafc;
    color: #0f172a;
    font-weight: 700;
    padding: 4.5px 6px;
    vertical-align: bottom;
  }}
  td {{
    border-bottom: 1px solid #e2e8f0;
    padding: 4px 6px;
    vertical-align: top;
    color: #1e293b;
  }}
  tr:last-child td {{ border-bottom: none; }}
  .num {{ text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }}
  .ctr {{ text-align: center; white-space: nowrap; }}
  .hl {{ font-weight: 700; color: #0f172a; }}

  /* Figures */
  figure {{
    margin: 8px 0 10px 0;
    padding: 8px;
    border: 1px solid #cbd5e1;
    background: #ffffff;
    page-break-inside: avoid;
  }}
  figcaption {{
    margin-top: 6px;
    font-size: 8.3pt;
    color: #334155;
    text-align: left;
    line-height: 1.36;
  }}
  .fig-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr 1fr;
    gap: 8px;
  }}
  .subfig {{
    border: 1px solid #cbd5e1;
    background: #f8fafc;
  }}
  .subfig img {{
    width: 100%;
    display: block;
    border-bottom: 1px solid #cbd5e1;
  }}
  .subcap {{
    padding: 4px 6px;
    font-size: 7.7pt;
    color: #1e293b;
    text-align: left;
    line-height: 1.32;
  }}

  /* Code */
  code {{
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    font-size: 8.1pt;
    background: #f1f5f9;
    padding: 0.5px 3.5px;
    border-radius: 3px;
    color: #0f172a;
  }}
  pre {{
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    font-size: 7.8pt;
    line-height: 1.4;
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-left: 3px solid #1e3a8a;
    padding: 7px 10px;
    margin: 5px 0 8px 0;
    overflow-x: auto;
    text-align: left;
    page-break-inside: avoid;
  }}
  pre code {{ background: transparent; padding: 0; }}

  .note-box {{
    border-left: 3px solid #1e3a8a;
    background: #f8fafc;
    padding: 6px 10px;
    margin: 6px 0 8px 0;
    font-size: 8.7pt;
    line-height: 1.42;
    page-break-inside: avoid;
  }}
  .refs {{
    font-size: 8.4pt;
    line-height: 1.42;
    padding-left: 18px;
    text-align: left;
  }}
  .refs li {{ margin-bottom: 3px; }}
  .grid-2 {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
  }}
</style>
</head>
<body>

<div class="paper-header">
  <div class="course-line">CS419: Information Retrieval &mdash; Coursework Technical Report</div>
  <h1>PrismSearch: An Interactive Multimodal Image Retrieval Engine with Hybrid Fusion, Dual-Edge Sketch Matching, and Composed Query Composition</h1>
  <div class="author-block">
    <strong>Cao Quang Hung</strong> (Student ID: <code>24125010</code>)<br/>
    <span class="affil">Faculty of Information Technology, University of Science, VNU-HCM (HCMUS)</span><br/>
    <span class="repo">Source Repository: github.com/caoquanghung/PrismSearch &middot; December 2026</span>
  </div>
</div>

<div class="abstract">
  <div class="abstract-title">Abstract</div>
  We present <strong>PrismSearch</strong>, an interactive multimodal image retrieval system supporting free-text queries with inline linguistic negation, freehand sketch-based image retrieval (SBIR), example-based similarity search, and composed image retrieval (CIR) via geometric vector composition and optional vision-language rewriting. To bridge the resource disparity between offline evaluation on standard laptops and large-scale interactive demonstration, PrismSearch implements a unified <em>Dual-Profile</em> backend (<code>local</code> vs. <code>kaggle</code>) built entirely on open-source components without container daemons. At the retrieval core, shared <strong>OpenCLIP SigLIP</strong> embeddings are persisted in an <strong>Embedded Qdrant</strong> multi-vector index (<code>photo</code>, <code>edge</code>, sparse <code>bm25</code>) and accelerated at runtime by an in-memory FP16 CUDA/BLAS matrix engine, reducing 25,000-image ranking latency from 696.0 ms to 1.5&ndash;3.5 ms. Across controlled ablations on 100 real Openverse images, Distribution-Based Score Fusion (DBSF) improves text R@1 from 0.683 to 0.900 (+21.7%) over dense-only retrieval, while zero-shot Dual-Edge indexing increases SBIR mAP@10 from 0.348 to 0.689 with zero additional neural parameters.
  <div class="keywords"><strong>Keywords:</strong> Multimodal Image Retrieval, Hybrid Dense-Sparse Fusion, Sketch-Based Retrieval, Composed Image Retrieval, SLERP, Orthogonal Rejection, Maximal Marginal Relevance.</div>
</div>

<h2>1. Introduction &amp; Problem Formulation</h2>
<p>
  Conventional keyword-based image search systems require user intent to align with textual metadata, whereas purely dense vision-language pipelines (such as standard CLIP over an approximate nearest-neighbor index) exhibit five well-known failure modes in interactive settings:
</p>
<ol>
  <li><strong>Lexical Blindness:</strong> Contrastive embeddings capture holistic scene semantics but frequently under-weight exact entity tokens, rare attributes, or catalog tags.</li>
  <li><strong>Sketch&ndash;Photo Domain Gap:</strong> Raw human doodles are sparse monochromatic line drawings on blank backgrounds, causing severe patch-level feature mismatch against textured RGB photographs when downsampled to Vision Transformer input resolution.</li>
  <li><strong>Negation Collapse ("Bag-of-Concepts" Bias):</strong> Encoding negative phrases such as <em>"forest without snow"</em> directly through contrastive text encoders elevates activations for the negated noun (<code>"snow"</code>), inadvertently ranking undesired imagery higher.</li>
  <li><strong>Hyperspherical Distortion &amp; Complex Edits:</strong> Naive linear interpolation (LERP) between a visual anchor and a text modification vector traverses the interior chord of the unit hypersphere rather than its geodesic surface, while single-vector composition struggles on multi-clause or non-English (e.g., Vietnamese) edits.</li>
  <li><strong>Serving &amp; Deployment Friction:</strong> Containerized vector search engines (Docker-based clusters) cannot run inside restricted notebook sandboxes such as Kaggle, whereas in-process Python/SQLite local stores exhibit ~700 ms latency at 25k scale.</li>
</ol>
<p>
  PrismSearch addresses all five challenges within a unified FastAPI + React/TypeScript web application supporting interactive facet filtering, diversity control, relevance feedback, and real-time diagnostic transparency.
</p>

<h2>2. System Architecture &amp; Dual-Profile Strategy</h2>
<p>
  PrismSearch separates presentation logic (<code>React 19 + Vite + TypeScript</code>) from retrieval computation (<code>FastAPI</code>) behind a typed JSON schema and configurable API origin (<code>localStorage</code> tunnel switcher). This decoupling enables a <strong>Dual-Profile Execution Strategy</strong> (<code>PRISM_PROFILE=local | kaggle</code>) within one codebase:
</p>
<ul>
  <li><strong>Offline Evaluation Profile (<code>local</code>):</strong> Targets grading reproducibility on consumer hardware (Apple Silicon or x86 laptops, ~600 MB RAM) using <code>ViT-B-16-SigLIP</code> (768-D, 224 px) with an automatic runtime <code>MPS &rarr; CPU</code> fallback when host Metal shader versions mismatch PyTorch kernels.</li>
  <li><strong>GPU Demonstration Profile (<code>kaggle</code>):</strong> Targets large-scale interactive serving on Kaggle Free (<code>2&times;NVIDIA T4</code>, 32 GB total VRAM) across <strong>25,000 Flickr30k images</strong>. GPU 0 (<code>cuda:0</code>) hosts <code>ViT-SO400M-14-SigLIP-384</code> (1152-D, FP16) plus the FP16 ranking matrices, while GPU 1 (<code>cuda:1</code>) isolates an optional <code>Qwen/Qwen2.5-VL-3B-Instruct</code> rewriter, exposed via a Cloudflare HTTPS Quick Tunnel.</li>
</ul>

<figure>
  <svg viewBox="0 0 820 156" width="100%" xmlns="http://www.w3.org/2000/svg" style="font-family: -apple-system, Helvetica, Arial, sans-serif;">
    <defs>
      <marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#1e3a8a"/>
      </marker>
    </defs>
    <rect x="6" y="10" width="180" height="136" rx="4" fill="#f8fafc" stroke="#475569" stroke-width="1.2"/>
    <text x="96" y="28" text-anchor="middle" font-size="9.5" font-weight="700" fill="#0f172a">Client Tier (React 19 + TS)</text>
    <rect x="16" y="38" width="160" height="24" rx="2" fill="#fff" stroke="#94a3b8"/>
    <text x="96" y="53.5" text-anchor="middle" font-size="8.4" fill="#1e293b">Text / Negation / SLERP α-Slider</text>
    <rect x="16" y="68" width="160" height="24" rx="2" fill="#fff" stroke="#94a3b8"/>
    <text x="96" y="83.5" text-anchor="middle" font-size="8.4" fill="#1e293b">perfect-freehand Ink Canvas</text>
    <rect x="16" y="98" width="160" height="38" rx="2" fill="#fff" stroke="#94a3b8"/>
    <text x="96" y="114" text-anchor="middle" font-size="8.4" fill="#1e293b">Dataset Picker &middot; Drag-Drop</text>
    <text x="96" y="128" text-anchor="middle" font-size="8.1" fill="#1e3a8a">MMR Slider &middot; Lightbox &middot; Feedback (+/-)</text>

    <line x1="186" y1="78" x2="218" y2="78" stroke="#1e3a8a" stroke-width="1.5" marker-end="url(#arr)"/>

    <rect x="220" y="10" width="286" height="136" rx="4" fill="#f8fafc" stroke="#475569" stroke-width="1.2"/>
    <text x="363" y="28" text-anchor="middle" font-size="9.5" font-weight="700" fill="#0f172a">Application &amp; Encoding Tier (FastAPI)</text>
    <rect x="230" y="38" width="128" height="42" rx="2" fill="#fff" stroke="#94a3b8"/>
    <text x="294" y="55" text-anchor="middle" font-size="8.4" font-weight="600" fill="#0f172a">Regex Negation Parser</text>
    <text x="294" y="69" text-anchor="middle" font-size="8" fill="#475569">+ Dual SHA-256 LRU Cache</text>
    <rect x="366" y="38" width="130" height="42" rx="2" fill="#fff" stroke="#94a3b8"/>
    <text x="431" y="55" text-anchor="middle" font-size="8.4" font-weight="600" fill="#0f172a">Qwen2.5-VL-3B-Instruct</text>
    <text x="431" y="69" text-anchor="middle" font-size="8" fill="#475569">Opt-in CIR Rewrite (cuda:1)</text>
    <rect x="230" y="88" width="266" height="48" rx="2" fill="#eff6ff" stroke="#1e3a8a"/>
    <text x="363" y="104" text-anchor="middle" font-size="8.7" font-weight="700" fill="#1e3a8a">OpenCV Preprocess + OpenCLIP SigLIP</text>
    <text x="363" y="117" text-anchor="middle" font-size="8" fill="#1e293b">Local: ViT-B-16 (768-D) | Kaggle: SO400M-384 (1152-D)</text>
    <text x="363" y="130" text-anchor="middle" font-size="8" fill="#1e293b">SLERP Composition &middot; Gram-Schmidt Rejection &middot; Rocchio</text>

    <line x1="506" y1="78" x2="538" y2="78" stroke="#1e3a8a" stroke-width="1.5" marker-end="url(#arr)"/>

    <rect x="540" y="10" width="274" height="136" rx="4" fill="#f8fafc" stroke="#475569" stroke-width="1.2"/>
    <text x="677" y="28" text-anchor="middle" font-size="9.5" font-weight="700" fill="#0f172a">Storage &amp; Accelerated Ranking Tier</text>
    <rect x="550" y="38" width="254" height="46" rx="2" fill="#fff" stroke="#94a3b8"/>
    <text x="677" y="53" text-anchor="middle" font-size="8.4" font-weight="600" fill="#0f172a">Embedded Qdrant Disk Store (prism_images)</text>
    <text x="677" y="66" text-anchor="middle" font-size="8" fill="#334155">photo (Cosine) &middot; edge (Canny Proxy) &middot; bm25 (IDF)</text>
    <text x="677" y="78" text-anchor="middle" font-size="7.9" fill="#475569">Facet Payloads: category, dominant_color, aspect, tags</text>
    <rect x="550" y="92" width="254" height="44" rx="2" fill="#fff" stroke="#94a3b8"/>
    <text x="677" y="109" text-anchor="middle" font-size="8.4" font-weight="600" fill="#0f172a">_HotInMemoryIndex (FP16 CUDA / NumPy BLAS)</text>
    <text x="677" y="123" text-anchor="middle" font-size="8" fill="#334155">Bitmask Pre-Filter &rarr; DBSF/RRF &rarr; Greedy MMR (&lt; 4 ms)</text>
  </svg>
  <figcaption><strong>Figure 1:</strong> Dual-Profile three-tier architecture of PrismSearch. Persistent Qdrant disk collections hydrate into contiguous FP16 CUDA/BLAS tensors and an in-memory inverted BM25 index at server startup, avoiding Docker requirements while enabling sub-5 ms ranking on 25,000 images.</figcaption>
</figure>

<h2>3. Retrieval Core Methodology &amp; Design Rationale</h2>
<p>
  Each stage of the retrieval pipeline is engineered to eliminate a specific failure mode of baseline multimodal pipelines. Table 1 summarizes the architectural selections and rejected alternatives, followed by detailed mathematical formulations and rationales.
</p>

<h3>3.1 Shared Multimodal Representation (OpenCLIP SigLIP)</h3>
<p>
  All photographs, edge maps, sketches, and text strings are encoded into an L2-normalized unit hypersphere &Sopf;<sup>D&minus;1</sup> using <strong>SigLIP</strong> [1] via <code>open_clip_torch</code> (<code>webli</code> pretrained weights). Unlike standard OpenAI CLIP [2], which applies batch-coupled global softmax over cross-entropy InfoNCE loss, SigLIP optimizes a pairwise sigmoid binary classification objective across image&ndash;text pairs. This decouples negative-sample batch calibration and yields sharper zero-shot alignment for fine-grained modifiers. Furthermore, the Kaggle backbone (<code>ViT-SO400M-14-SigLIP-384</code>) operates at 384&times;384 px with patch size 14, yielding <strong>729 visual tokens per image</strong> (27&times;27) compared with 49 tokens in <code>ViT-B/32</code>, preserving small foreground entities and thin sketch strokes.
</p>

<h3>3.2 Multi-Vector Storage &amp; In-Memory Acceleration</h3>
<p>
  Catalog records are persisted in an <strong>Embedded Qdrant</strong> database (<code>QdrantClient(path="data/qdrant")</code>) storing three named vectors per item: dense <code>photo</code>, dense <code>edge</code> (both Cosine), and sparse <code>bm25</code> with inverse document frequency weighting (<code>Modifier.IDF</code>) over a deterministic 2<sup>20</sup> BLAKE2b token hash space (<code>build_sparse_bm25_vector</code>).
</p>
<p>
  <strong>Rationale over Alternatives:</strong> Containerized engines such as Marqo, Weaviate, or Vespa require Docker daemons, which are unsupported inside Kaggle notebook sandboxes. Pure FAISS lacks native sparse BM25 inverted indexing and unified payload filtering. However, profiling Qdrant Local Mode on 25,000&times;1,152-D vectors revealed a <code>696.0 ms</code> query bottleneck caused by per-query Python/SQLite iteration. Because the entire 25k&times;1152-D corpus occupies only <code>57.6 MB</code> in FP16, PrismSearch retains Qdrant on disk as portable source-of-truth while hydrating <code>_HotInMemoryIndex</code> into a contiguous FP16 <code>cuda:0</code> tensor (or float32 NumPy BLAS array on CPU), inverted BM25 postings, and facet bitmasks at startup&mdash;cutting ranking time to <strong>1.5&ndash;3.5 ms</strong>.
</p>

<h3>3.3 Hybrid Dense&ndash;Sparse Fusion (DBSF) &amp; Single-Stage Pre-Filtering</h3>
<p>
  For text-bearing queries, dense visual-semantic scores s<sub>dense</sub>(d) and sparse BM25 scores s<sub>bm25</sub>(d) (indexed over captions and tags with title weight 1.0, category weight 0.8, and tag weight 1.2) are fused via <strong>Distribution-Based Score Fusion (DBSF)</strong>. Each modality branch <em>m</em> is independently z-normalized within a [&mu;<sub>m</sub>&minus;3&sigma;<sub>m</sub>, &mu;<sub>m</sub>+3&sigma;<sub>m</sub>] window before convex combination:
</p>
<div class="eq-row">
  <div class="eq-math">
    s&#770;<sub>m</sub>(d) = clip(&thinsp;[&thinsp;s<sub>m</sub>(d) &minus; (&mu;<sub>m</sub> &minus; 3&sigma;<sub>m</sub>)&thinsp;] / (6&sigma;<sub>m</sub>),&thinsp; 0,&thinsp; 1&thinsp;), &nbsp;&nbsp;&nbsp;
    S<sub>DBSF</sub>(d) = w<sub>dense</sub> s&#770;<sub>dense</sub>(d) + w<sub>bm25</sub> s&#770;<sub>bm25</sub>(d)
  </div>
  <div class="eq-num">(1)</div>
</div>
<p>
  Degenerate single-hit lexical distributions (&sigma; &lt; 10<sup>&minus;6</sup>) are mapped to a calibrated 0.75 boost to prevent division collapse. <strong>Rationale:</strong> Rank-only Reciprocal Rank Fusion (RRF) [3] discards absolute similarity margins; DBSF retains strong confidence peaks when exact keywords match while falling back smoothly to dense semantics when lexical overlap is absent. Metadata constraints (dominant color, orientation, category) execute via bitmask pre-filtering prior to top-<em>K</em> scoring so rare facet intersections never return truncated lists.
</p>

<h3>3.4 Zero-Shot Dual-Edge Sketch Retrieval (SBIR)</h3>
<p>
  Interactive sketches are captured via <code>perfect-freehand</code> on HTML5 Canvas and preprocessed on the server using <code>opencv-python-headless</code>: non-background ink pixels are isolated via tight bounding-box cropping, padded proportionally, and thickened with <strong>adaptive morphological dilation</strong> so 1-px strokes remain visible after ViT downsampling. Offline during indexing, every dataset photograph passes through a median-anchored <strong>Canny edge detector</strong> (<code>extract_edge_contour_image</code>, inverted to black strokes on white canvas) and is encoded into Qdrant's <code>edge</code> vector using the same SigLIP backbone. Sketch queries score both branches concurrently:
</p>
<div class="eq-row">
  <div class="eq-math">
    S<sub>SBIR</sub>(q, d) = 0.45 &middot; cos(q, v<sub>d</sub><sup>photo</sup>) + 0.55 &middot; cos(q, v<sub>d</sub><sup>edge</sup>)
  </div>
  <div class="eq-num">(2)</div>
</div>
<p>
  <strong>Rationale:</strong> Training or loading a specialized sketch-only neural network would double model memory and lose open-vocabulary flexibility. Extracting structural Canny contours as a dual index proxy bridges the texture domain gap with <strong>0 MB extra model weights</strong> while retaining RGB semantic cues (0.45 weight).
</p>

<h3>3.5 Two-Tier Composed Image Retrieval (Geodesic SLERP &amp; Opt-in VLM)</h3>
<p>
  When combining a visual anchor <strong>v</strong><sub>vis</sub> (uploaded image, catalog anchor, or sketch) with modification text <strong>v</strong><sub>txt</sub>, Tier 1 computes <strong>Spherical Linear Interpolation (SLERP)</strong> along the unit hypersphere &Sopf;<sup>D&minus;1</sup> parameterized by user slider &alpha; &isin; [0, 1] and inter-vector angle &Omega; = arccos(<strong>v</strong><sub>vis</sub>&middot;<strong>v</strong><sub>txt</sub>):
</p>
<div class="eq-row">
  <div class="eq-math">
    SLERP(<strong>v</strong><sub>vis</sub>, <strong>v</strong><sub>txt</sub>; &alpha;) = [ sin(&alpha;&Omega;) / sin(&Omega;) ] <strong>v</strong><sub>vis</sub> + [ sin((1&minus;&alpha;)&Omega;) / sin(&Omega;) ] <strong>v</strong><sub>txt</sub>
  </div>
  <div class="eq-num">(3)</div>
</div>
<p>
  <strong>Rationale for Two Tiers:</strong> Unlike LERP, SLERP preserves unit norm and constant angular velocity along the manifold in &lt;0.1 ms. For complex compositional reasoning or non-English queries (such as Vietnamese edits), an <strong>opt-in</strong> Tier 2 rewriter invokes <code>Qwen/Qwen2.5-VL-3B-Instruct</code> [4] on <code>cuda:1</code> (<code>max_new_tokens=72</code>) to jointly inspect the reference image and instruction, outputting a structured JSON pair (clean English visual target + negative concepts) fed into Tier 1. Making the VLM opt-in and LRU-cached avoids multi-second autoregressive latency on ordinary queries.
</p>

<h3>3.6 Linguistic Negation via Gram-Schmidt Orthogonal Rejection</h3>
<p>
  A deterministic regex parser (<code>parse_multimodal_text_query</code>) extracts inline negations (<code>without X</code>, <code>no X</code>, <code>excluding X</code>, <code>-token</code>) and merges them with the explicit exclusion input. Each forbidden concept vector <strong>v</strong><sub>neg</sub> is removed from the unit query <strong>q</strong> via <strong>Gram-Schmidt orthogonal rejection</strong> with mild repulsion (&gamma; = 1.0, &beta;<sub>rep</sub> = 0.20 by default):
</p>
<div class="eq-row">
  <div class="eq-math">
    <strong>q</strong><sub>&perp;</sub> = norm(&thinsp;<strong>q</strong> &minus; &gamma; &middot; max(0, <strong>q</strong> &middot; <strong>v</strong><sub>neg</sub>) <strong>v</strong><sub>neg</sub> &minus; &beta;<sub>rep</sub> <strong>v</strong><sub>neg</sub>&thinsp;)
  </div>
  <div class="eq-num">(4)</div>
</div>
<p>
  <strong>Rationale:</strong> Because contrastive models act approximately as bags-of-concepts, zeroing the positive projection onto <strong>v</strong><sub>neg</sub> mathematically forces cos(<strong>q</strong><sub>&perp;</sub>, <strong>v</strong><sub>neg</sub>) &le; 0 while preserving orthogonal positive scene semantics.
</p>

<h3>3.7 Diversification (MMR), Rocchio Feedback &amp; Latency Engineering</h3>
<p>
  To mitigate redundant near-duplicate photo bursts, PrismSearch over-fetches a 4&times; candidate pool <em>C</em> and performs vectorized <strong>Greedy Maximal Marginal Relevance (MMR)</strong> [5] driven by diversity &delta; &isin; [0, 0.95] (&lambda; = 1 &minus; &delta;):
</p>
<div class="eq-row">
  <div class="eq-math">
    d<sup>*</sup> = argmax<sub>d &isin; C &#8726; S</sub> [&thinsp;&lambda; &middot; rel&#770;(d) &minus; (1 &minus; &lambda;) &middot; max<sub>j &isin; S</sub> cos(<strong>v</strong><sub>d</sub>, <strong>v</strong><sub>j</sub>)&thinsp;]
  </div>
  <div class="eq-num">(5)</div>
</div>
<p>
  User likes/dislikes trigger interactive <strong>Rocchio relevance feedback</strong> [6] (centroid shifts with weights <em>w</em><sub>+</sub> = 0.35, <em>w</em><sub>&minus;</sub> = 0.25) plus negative ID filtering. Dual thread-safe SHA-256 LRU caches (512 embeddings, 256 VLM rewrites), 120 ms UI slider debouncing, and <code>Cache-Control: max-age=86400</code> WebP thumbnails ensure interactive slider drags trigger zero GPU re-encoding.
</p>

<div class="table-wrap">
  <div class="caption"><strong>Table 1:</strong> Summary of Retrieval Core component selections, rejected alternatives, and primary engineering rationale.</div>
  <table>
    <thead>
      <tr>
        <th style="width:18%;">Subsystem</th>
        <th style="width:27%;">Selected Technique</th>
        <th style="width:22%;">Alternative Rejected</th>
        <th>Engineering &amp; Algorithmic Rationale</th>
      </tr>
    </thead>
    <tbody>
      <tr><td><strong>Encoder</strong></td><td>SigLIP (<code>ViT-B-16</code> / <code>SO400M-384</code>)</td><td>OpenAI CLIP ViT-B/32</td><td>Pairwise sigmoid loss &amp; 729 patch tokens preserve fine detail &amp; thin sketch strokes.</td></tr>
      <tr><td><strong>Vector Store</strong></td><td>Embedded Qdrant + FP16 Hot-Cache</td><td>Marqo / Weaviate / FAISS</td><td>Zero Docker (runs on Kaggle &amp; laptops), native sparse+dense multi-vectors, &lt;4 ms rank.</td></tr>
      <tr><td><strong>Hybrid Fusion</strong></td><td>DBSF (Dense + Sparse BM25 IDF)</td><td>Dense-only / Rank-only RRF</td><td>Preserves branch score margins; +21.7% R@1 over dense-only, +6.7% over RRF.</td></tr>
      <tr><td><strong>Sketch SBIR</strong></td><td>OpenCV Dilation + Dual Photo/Edge</td><td>Raw sketch / Separate CNN</td><td>Eliminates domain/resolution mismatch with 0 MB extra neural parameters (~2&times; mAP@10).</td></tr>
      <tr><td><strong>CIR &amp; Rewrite</strong></td><td>Geodesic SLERP + Opt-in Qwen2.5-VL</td><td>LERP / Always-on VLM</td><td>Manifold-exact fusion (&lt;0.1 ms) + multilingual/complex VLM edits on demand only.</td></tr>
      <tr><td><strong>Negation</strong></td><td>Regex Parser + Orthogonal Rejection</td><td>Raw negative prompt text</td><td>Suppresses contrastive bag-of-concepts bias by enforcing <strong>q</strong><sub>&perp;</sub>&middot;<strong>v</strong><sub>neg</sub> &le; 0.</td></tr>
    </tbody>
  </table>
</div>

<h2>4. Experimental Evaluation</h2>
<h3>4.1 Datasets &amp; Measurement Protocol</h3>
<p>
  Evaluation was conducted in two complementary environments using real measurements only:
</p>
<ul>
  <li><strong>Ablation Benchmark (Local CPU, <code>N=100</code>):</strong> Implemented in <code>scripts/evaluate_retrieval.py</code> over 100 real Creative Commons photographs across 10 topics fetched from the Openverse API and indexed with <code>ViT-B-16-SigLIP</code>. Query caches were cleared before every configuration suite.</li>
  <li><strong>Production Serving Benchmark (Kaggle <code>2&times;T4</code>, <code>N=25,000</code>):</strong> Measured over 25,000 Flickr30k images indexed with <code>ViT-SO400M-14-SigLIP-384</code> via in-process <code>time.perf_counter()</code> telemetry (<code>QueryDiagnostics</code>) exposed by the live FastAPI backend.</li>
</ul>
<div class="note-box">
  <strong>Protocol Scope &amp; Transparent Limitations:</strong> (1) The <code>N=100</code> ablation uses automated synthetic ground-truth probes rather than human-annotated relevance splits: the 60 text queries use each image's caption title to retrieve its exact source ID (which inherently favors lexical BM25 fusion), and the 20 SBIR queries use OpenCV Canny edge contours extracted from source images as sketch proxies rather than human freehand drawings. (2) Production latency values report <em>server-side GPU/BLAS computation</em> after model warmup, excluding ~60&ndash;150 ms Cloudflare Tunnel RTT and initial cold-start loading. For uncached Dual-Edge Sketch, total time (<code>92.8 ms</code>) and cached rank time (<code>2.3 ms</code>) were measured directly; encode time (<code>~90 ms</code>) is derived by subtraction.
</div>

<h3>4.2 Quantitative Ablation &amp; Serving Latency</h3>
<div class="grid-2">
  <div class="table-wrap">
    <div class="caption"><strong>Table 2:</strong> Ablation metrics on Openverse (<code>N=100</code>, <code>ViT-B-16-SigLIP</code>).</div>
    <table>
      <thead>
        <tr><th>Configuration</th><th class="num">R@1</th><th class="num">R@5</th><th class="num">mAP@10</th></tr>
      </thead>
      <tbody>
        <tr><td>Text &middot; Dense-only (60q)</td><td class="num">0.683</td><td class="num">0.900</td><td class="num">0.779</td></tr>
        <tr><td>Text &middot; Hybrid RRF (60q)</td><td class="num">0.833</td><td class="num">0.983</td><td class="num">0.903</td></tr>
        <tr><td class="hl">Text &middot; Hybrid DBSF (60q)</td><td class="num hl">0.900</td><td class="num hl">1.000</td><td class="num hl">0.932</td></tr>
        <tr><td>SBIR &middot; Photo-only (20q)</td><td class="num">0.200</td><td class="num">0.550</td><td class="num">0.348</td></tr>
        <tr><td class="hl">SBIR &middot; Dual Photo+Edge (20q)</td><td class="num hl">0.500</td><td class="num hl">0.900</td><td class="num hl">0.689</td></tr>
      </tbody>
    </table>
  </div>
  <div class="table-wrap">
    <div class="caption"><strong>Table 3:</strong> Server-side latency on Flickr30k (<code>N=25,000</code>, Kaggle <code>2&times;T4</code>).</div>
    <table>
      <thead>
        <tr><th>Query Workload</th><th class="num">Encode</th><th class="num">Rank</th><th class="num">Total</th></tr>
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
<p>
  <strong>Key Findings:</strong> (i) Adding sparse BM25 via DBSF raises text R@1 by +0.217 over dense-only and +0.067 over RRF; (ii) Dual Photo+Edge indexing nearly doubles SBIR mAP@10 (0.348 &rarr; 0.689); and (iii) hydrating the FP16 GPU Hot-Cache accelerates 25k ranking from <code>696.0 ms</code> (unaccelerated Qdrant Local SQLite) down to <code>1.5&ndash;3.5 ms</code>.
</p>

<h3>4.3 Qualitative System Walkthrough (25,000 Flickr30k)</h3>
<figure>
  <div class="fig-grid">
    <div class="subfig">
      <img src="{img_bike}" alt="Freehand bicycle sketch SBIR" />
      <div class="subcap"><strong>(a) Dual-Edge SBIR:</strong> Five-stroke bicycle doodle retrieves top-6 cycling photos (2.5 ms cached).</div>
    </div>
    <div class="subfig">
      <img src="{img_sailboat}" alt="Composed sailboat sketch plus sunset ocean text" />
      <div class="subcap"><strong>(b) Sketch + Text CIR (SLERP):</strong> Sailboat doodle + <code>"sunset ocean"</code> (&alpha;=0.55) retrieves sunset boats (3.2 ms cached).</div>
    </div>
    <div class="subfig">
      <img src="{img_cir}" alt="Vietnamese VLM CIR rewrite and orthogonal negation" />
      <div class="subcap"><strong>(c) Vietnamese VLM CIR + Negation:</strong> Street anchor + Vietnamese edit yields neon night alleys rejecting <code>-daytime, -cars</code>.</div>
    </div>
  </div>
  <figcaption><strong>Figure 2:</strong> Captured frames from live interactive queries executed against the 25,000-image Flickr30k corpus on Kaggle <code>2&times;T4</code> (see accompanying recording <code>demo/PrismSearch_demo.mp4</code>).</figcaption>
</figure>

<h2>5. Reproducibility &amp; Usage Instructions</h2>
<p>
  <strong>Offline Grading Setup (from <code>24125010.zip</code>):</strong> The repository requires Python 3.12 and Node.js, with zero external container services:
</p>
<pre><code>make setup                                     # Install Python 3.12 + npm deps
make seed &amp;&amp; make index-mock                   # Option A: 0-MB smoke verification
make setup-ml &amp;&amp; make dataset-local &amp;&amp; make index  # Option B: SigLIP + Openverse
make backend                                   # Terminal 1: FastAPI on :8000
make frontend                                  # Terminal 2: React UI on :5173</code></pre>
<p>
  <strong>Kaggle <code>2&times;T4</code> Deployment:</strong> Execute <code>notebooks/01_kaggle_build_qdrant_index.ipynb</code> to index Flickr30k, launch <code>notebooks/02_kaggle_prism_server.ipynb</code> to obtain a Cloudflare Quick Tunnel URL, and apply that endpoint via the UI's top-right <em>Kaggle Tunnel</em> switcher. Unit and API integration tests pass <code>10/10</code> cleanly via <code>make test</code>.
</p>

<h2>6. Explicit Declarations: Retrieval Core, AI Tools &amp; Limitations</h2>
<p>
  <strong>Open-Source Retrieval Core Declaration:</strong> PrismSearch builds upon <code>open_clip_torch</code> (SigLIP <code>ViT-B-16-SigLIP</code> and <code>ViT-SO400M-14-SigLIP-384</code> pretrained weights), <code>qdrant-client</code> in Embedded Local Mode (multi-vector disk persistence for <code>photo</code>, <code>edge</code>, and sparse <code>bm25</code> with <code>Modifier.IDF</code>) augmented by our FP16 PyTorch/BLAS in-memory hot index, <code>opencv-python-headless</code> + <code>perfect-freehand</code> for sketch dilation and Canny edge extraction, <code>transformers</code> (optional <code>Qwen/Qwen2.5-VL-3B-Instruct</code> on <code>cuda:1</code>), and custom NumPy implementations of Geodesic SLERP, Gram-Schmidt Orthogonal Negation, Vectorized DBSF/RRF, and Greedy MMR.
</p>
<p>
  <strong>AI Tool Usage Disclosure:</strong> In accordance with course academic integrity guidelines, <strong>Google Antigravity</strong> (AI Coding Assistant) was used to scaffold the FastAPI + React/Vite/TypeScript monorepo, generate typed Pydantic/TypeScript schemas, draft the Embedded Qdrant hot-cache wrapper, OpenCV preprocessing utilities, automated Playwright demo recorder, pytest regression suite (<code>10/10</code>), and document typesetting scripts. All architectural trade-off decisions (<code>docs/DECISION_LOG.md</code>), dataset selection and Kaggle <code>2&times;T4</code> 25k execution, mathematical formulation checks, and live empirical verification were directed and audited by the student author.
</p>
<p>
  <strong>Limitations &amp; Future Work:</strong> First, the current index operates on static images; video retrieval would extend the pipeline via shot boundary keyframe extraction indexed as grouped payloads. Second, ablations currently rely on title/Canny proxies; evaluating against human-drawn sketch datasets (e.g., Sketchy) and human CIR triplets (e.g., CIRCO) remains natural future work.
</p>

<h2>References</h2>
<ol class="refs">
  <li>X. Zhai, B. Mustafa, A. Kolesnikov, and L. Beyer, &ldquo;Sigmoid Loss for Language Image Pre-Training (SigLIP),&rdquo; in <em>Proc. IEEE/CVF Int. Conf. on Computer Vision (ICCV)</em>, 2023.</li>
  <li>A. Radford et al., &ldquo;Learning Transferable Visual Models From Natural Language Supervision (CLIP),&rdquo; in <em>Proc. Int. Conf. on Machine Learning (ICML)</em>, 2021.</li>
  <li>G. V. Cormack, C. L. A. Clarke, and S. Buettcher, &ldquo;Reciprocal Rank Fusion Outperforms Condorcet and Individual Rank Learning Methods,&rdquo; in <em>Proc. ACM SIGIR</em>, 2009.</li>
  <li>S. Bai et al., &ldquo;Qwen2.5-VL Technical Report,&rdquo; <em>arXiv preprint arXiv:2502.13923</em>, 2025.</li>
  <li>J. Carbonell and J. Goldstein, &ldquo;The Use of MMR, Diversity-Based Reranking for Reordering Documents and Producing Summaries,&rdquo; in <em>Proc. ACM SIGIR</em>, 1998.</li>
  <li>J. J. Rocchio, &ldquo;Relevance Feedback in Information Retrieval,&rdquo; in <em>The SMART Retrieval System: Experiments in Automatic Document Processing</em>, Prentice-Hall, 1971.</li>
</ol>

</body>
</html>
"""


def main() -> None:
    if not DEMO_MP4.exists():
        raise SystemExit(f"Demo video not found at {DEMO_MP4}. Run scripts/record_demo.py first.")

    REPORT_PDF.parent.mkdir(parents=True, exist_ok=True)

    img_bike = extract_frame_data_url("00:00:45")
    img_sailboat = extract_frame_data_url("00:00:56")
    img_cir = extract_frame_data_url("00:01:35")

    html = build_html(img_bike, img_sailboat, img_cir)

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page()
        page.set_content(html, wait_until="load")
        page.pdf(
            path=str(REPORT_PDF),
            format="A4",
            print_background=True,
            display_header_footer=False,
            prefer_css_page_size=True,
        )
        browser.close()

    size_kb = REPORT_PDF.stat().st_size / 1024
    print(f"[report] Generated formal academic report {REPORT_PDF} ({size_kb:.1f} KiB)")


if __name__ == "__main__":
    main()
