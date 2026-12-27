# Architecture Decision Log & Implementation Plan — PrismSearch (`24125010`)

- **Project:** PrismSearch — Interactive Multimodal Image Search Engine (CS419 Information Retrieval, HCMUS)
- **Execution Environments:** Dual-Profile (`local` Laptop/Mac M1 MPS/CPU for offline grading + `kaggle` Free `2 × NVIDIA T4` 32 GB VRAM for SOTA 25k–30k corpus demo & benchmarks)
- **Submission Deadline:** 2026-12-31 23:59 (`24125010.zip`)

This document records the architectural decisions, SOTA & open-source trade-off analyses, dual-profile resource budgets, and phased implementation roadmap.

---

## 1. Architecture Decision Records (ADRs)

### ADR-001: Full-Stack Separation (FastAPI + React/Vite/TypeScript) & Configurable API Origin
- **Status:** Accepted (Implemented in Phase 1, Tunnel-ready in Phase 2)
- **Decision:** **FastAPI (Python 3.12) + React 19 (Vite 6 + TypeScript + Tailwind CSS v4)** with `VITE_API_BASE_URL` environment support.
- **Rationale:** Decoupling the UI from the Python retrieval server allows the exact same React frontend running locally on Mac (for lag-free 60fps demo recording) to switch seamlessly between a local FastAPI process (`http://127.0.0.1:8000`) and a GPU-accelerated Kaggle FastAPI backend exposed over a Cloudflare HTTPS Quick Tunnel (`cloudflared`).

---

### ADR-002: Dual-Profile Execution Strategy (`PRISM_PROFILE=local | kaggle`)
- **Status:** Accepted (Target for Phase 2–3)
- **Context:** Running the backend on Kaggle Free unlocks `2 × NVIDIA T4` (`32 GB VRAM` + `30 GB RAM`) and zero-download access to `25,000–31,783` real images (`/kaggle/input/` Unsplash 25k / Flickr30k). However, when the lecturer/TA grades `24125010.zip` offline later, any live Kaggle tunnel will be offline.
- **Decision:** Support two first-class profiles in a **single unified codebase** via `PRISM_PROFILE`:
  1. **`kaggle` Profile (SOTA Demo & Benchmark Mode):**
     - `cuda:0` (`16 GB` FP16): **`ViT-SO400M-14-SigLIP-384`** (`1152-D`, `384×384` = 729 visual tokens/image) over 25k–30k images.
     - `cuda:1` (`16 GB` FP16): Optional **`Qwen2.5-VL-3B-Instruct`** Smart CIR Query Rewriter & Vietnamese/English query decomposer.
     - Served via reproducible notebooks (`notebooks/01_kaggle_build_qdrant_index.ipynb` and `notebooks/02_kaggle_prism_server.ipynb` with `cloudflared` + CDN/WebP 480px thumbnails).
  2. **`local` Profile (Grader-Safe Offline Mode):**
     - Auto-selects `mps` / `cpu` with **`ViT-B-16-SigLIP`** (`768-D`, `< 650 MB` RAM) over a compact ~400-image multi-category dataset so graders can run the entire system locally in 2 commands without Docker or discrete GPUs.

---

### ADR-003: Open-Source-First Embedded Retrieval Engine (`qdrant-client` Local Mode)
- **Status:** Accepted (Scheduled for Phase 2)
- **Context:** Avoid reinventing vector storage, filtering, hybrid fusion, and diversification while ensuring zero Docker setup friction on both Kaggle notebooks (where Docker daemons cannot run!) and local grading laptops.
- **Decision:** Adopt **Embedded Qdrant (`QdrantClient(path="data/qdrant")`)** as the unified storage & hybrid ranking core.
- **Rationale:** Notice that **Kaggle notebooks do not support Docker containers**, which completely rules out Marqo, Weaviate Server, or Vespa on Kaggle — whereas `qdrant-client` Local Disk Mode runs natively inside Python on both Kaggle and local laptops, persists directly to a folder (mountable as a Kaggle Dataset for 3-second cold boots!), and provides native **Named Multi-Vectors** (`photo`, `edge`, sparse `bm25` with `Modifier.IDF`), `Filter`, `Prefetch` + `Fusion.DBSF`/`RRF`, `RecommendQuery`, and `models.Mmr`.

---

### ADR-004: Two-Tier Composed Image Retrieval (Fast Centered SLERP + Optional VLM-Assisted CIR)
- **Status:** Accepted (Scheduled for Phase 2–3)
- **Decision:**
  1. **Tier 1 — Fast Algebraic CIR (Always available in `local` & `kaggle`, `< 0.1 ms`):** Modality-Gap Centered Geodesic **SLERP** (ECCV 2024):
     $$\operatorname{SLERP}(\hat{\mathbf{v}}_{\text{vis}}, \hat{\mathbf{v}}_{\text{txt}}'; \alpha) = \frac{\sin(\alpha \Omega)}{\sin \Omega}\hat{\mathbf{v}}_{\text{vis}} + \frac{\sin((1 - \alpha)\Omega)}{\sin \Omega}\hat{\mathbf{v}}_{\text{txt}}'$$
  2. **Tier 2 — Smart VLM CIR Rewriter (Active when `kaggle` `cuda:1` VLM is enabled, toggleable on UI):** `Qwen2.5-VL-3B-Instruct` inspects the reference image + user modification text (supporting complex spatial edits, explicit removals, and Vietnamese prompts) to emit a clean target visual description + negative concepts list fed into Tier 1 + Qdrant Hybrid Search.

---

### ADR-005: Linguistic Negation Handling (Orthogonal Vector Rejection + Auto Negation Parser)
- **Status:** Accepted (Scheduled for Phase 2)
- **Decision:** Parse `"without X"`, `"no X"`, and `"-keyword"` automatically (alongside the explicit Exclude Concept input) and apply **Gram-Schmidt Orthogonal Vector Rejection** prior to querying Qdrant:
  $$\mathbf{q}_{\perp} = \operatorname{norm}\!\Big(\hat{\mathbf{q}} - \gamma \max\!\big(0, \hat{\mathbf{q}} \cdot \hat{\mathbf{v}}_{\text{neg}}\big)\hat{\mathbf{v}}_{\text{neg}} - \beta_{\text{rep}}\hat{\mathbf{v}}_{\text{neg}}\Big)$$

---

### ADR-006: Zero-Shot Sketch-Based Image Retrieval (`opencv-python-headless` + `perfect-freehand` + Dual `photo`/`edge` Vectors)
- **Status:** Accepted (Scheduled for Phase 2 & Phase 4)
- **Decision:**
  1. **Frontend:** **`perfect-freehand`** (~4 KB) for smooth tapered ink drawing, exported as compact compressed PNG/WebP (`~10–20 KB`) for fast tunnel transport.
  2. **Backend:** **`opencv-python-headless`** for ink bounding-box crop, adaptive morphological dilation, and offline Canny contour extraction indexed into Qdrant's `"edge"` named vector using the same active SigLIP backbone (`ViT-SO400M-14-384` on Kaggle or `ViT-B-16` locally).

---

### ADR-007: Low-Latency Serving, Tunnel Optimization & Caching
- **Status:** Accepted (Scheduled for Phase 2–3)
- **Decision:**
  1. **SHA-256 LRU Embedding Cache (`maxsize=512`):** Interactive $\alpha$-slider drags, MMR toggles, and facet filter changes reuse cached embeddings with `0 ms` GPU re-encoding.
  2. **CDN / WebP Thumbnail Delivery:** Use Unsplash CDN resize params (`?w=480&q=80&fm=webp`) or pre-generated `25 KB` WebP thumbnails with `Cache-Control: public, max-age=86400` so tunnel bandwidth only carries lightweight JSON (`~8 KB`).
  3. **Background Lifespan Warmup + `asyncio.to_thread` Inference Lock.**

---

## 2. Dual-Profile Resource & Performance Matrix

| Metric | `PRISM_PROFILE=local` (Laptop / Grader) | `PRISM_PROFILE=kaggle` (`2 × T4` 32 GB VRAM) |
| :--- | :--- | :--- |
| **Backbone** | `ViT-B-16-SigLIP` (`768-D`, `224px`) | `ViT-SO400M-14-SigLIP-384` (`1152-D`, `384px`) |
| **Smart VLM Assistant** | Disabled (uses Fast SLERP + Parser) | `Qwen2.5-VL-3B-Instruct` on `cuda:1` (~6.5 GB FP16) |
| **Target Corpus Size** | `300 – 600` images | `25,000 – 31,783` images (Unsplash 25k / Flickr30k) |
| **Memory Footprint** | `~580 – 650 MB` Unified RAM | `~2.2 GB` on `cuda:0` + `~6.5 GB` on `cuda:1` (well within `2 × 16 GB`) |
| **Search Latency** | `~20 ms` cold / `~3 ms` cached | `~30 ms` GPU (+ `~100 ms` tunnel) / `~350 ms` when VLM Rewrite toggled on |

---

## 3. Phased Implementation Roadmap (Target: 2026-12-31)

- **Phase 1 — Foundation, Typed Contracts & GitHub Setup (Done — 2026-12-26/27):**
  - Monorepo scaffold, FastAPI + React/TS contracts, unit/API test harness, GitHub repository (`caoquanghung/PrismSearch`).
- **Phase 2 — Open-Source `RetrievalService` & Dual-Profile Core (2026-12-27):**
  - Implement `PRISM_PROFILE=local|kaggle` config & `VITE_API_BASE_URL` client support; integrate `qdrant-client` (multi-vector `photo` + `edge` + sparse `Modifier.IDF` BM25, `Fusion.DBSF`/`RRF`, `RecommendQuery`, `Mmr`) and `opencv-python-headless`; implement Centered SLERP + Orthogonal Negation + Query Parser + optional `vlm_rewriter.py` hook + LRU Cache.
- **Phase 3 — Kaggle `2×T4` Notebooks (25k Corpus), Local Fallback Corpus & Quantitative Eval (2026-12-28):**
  - Build `notebooks/01_kaggle_build_qdrant_index.ipynb` and `notebooks/02_kaggle_prism_server.ipynb` (`cloudflared` tunnel); prepare compact ~400-image `local` fallback dataset; run `scripts/evaluate_retrieval.py` for report ablation tables.
- **Phase 4 — Interactive UI Polish (`perfect-freehand`, MMR, Smart Rewrite Toggle) (2026-12-29):**
  - Upgrade `SketchPad.tsx` with `perfect-freehand`, add MMR Diversity slider, VLM Smart Rewrite toggle, 1-click presets, `"Load More"` pagination, global drag-and-drop, and Lightbox keyboard shortcuts.
- **Phase 5 — Report, 60fps Video Demo & Final Submission Package (2026-12-30 – 2026-12-31):**
  - Record 2–3 min demo on Mac connected to 25k-image Kaggle backend; finalize PDF report/slides (declaring Retrieval Core & AI Tools Used); verify offline `local` execution from extracted `dist/24125010.zip`.
