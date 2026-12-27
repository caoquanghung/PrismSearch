# Architecture Decision Log & Implementation Plan — PrismSearch (`24125010`)

- **Project:** PrismSearch — Interactive Multimodal Image Search Engine (CS419 Information Retrieval, HCMUS)
- **Target Hardware:** Apple M1 (8 GB Unified Memory, MPS acceleration)
- **Submission Deadline:** 2026-12-31 23:59 (`24125010.zip`)

This document records the architectural decisions, SOTA trade-off analyses, resource budgets, and phased implementation roadmap for `RetrievalService` and the full-stack application.

---

## 1. Architecture Decision Records (ADRs)

### ADR-001: Full-Stack Separation (FastAPI + React/Vite/TypeScript)
- **Status:** Accepted (Implemented in Phase 1)
- **Context:** The assignment requires an interactive interface for submitting queries (text, sketch, composed) and browsing results.
- **Options Considered:**
  1. Python + Streamlit monolith (fast prototype, limited canvas pointer control and rerun state latency).
  2. FastAPI (Python 3.12) + React 19 (Vite 6 + TypeScript + Tailwind CSS v4).
- **Decision:** **FastAPI + React/TypeScript**.
- **Rationale:** HTML5 `<canvas>` with pointer-capture, undo stack, live stroke-end triggers, responsive grid, and lightbox browsing require fine-grained client-side state without full-page reruns. Strict Pydantic v2 ↔ TypeScript contracts keep the API boundary clean.

---

### ADR-002: Vision-Language Backbone Selection (`ViT-B-16-SigLIP` vs. `ViT-B-32` vs. Dual-Backbone + Cross-Encoder)
- **Status:** Accepted (Target for Phase 2–3)
- **Context:** SOTA interactive retrieval systems (VBS 2024–2025: *ViFi*, *Vortex*) combine OpenCLIP, SigLIP, and Cross-Encoders (e.g., BLIP-2 ITM). However, Apple M1 8 GB RAM imposes a strict memory ceiling (~700 MB budget for backend).
- **Trade-off Analysis:**
  - `OpenCLIP ViT-B-32` (`laion2b_s34b_b79k`): ~340 MB, ~15 ms encode on MPS, broad recall, but coarse `32x32` patches lose fine sketch/object detail.
  - `SigLIP ViT-B-16-SigLIP` (`webli`, 768-D via `open_clip`): ~480 MB, `16x16` patches (4× finer spatial resolution for sketches & small objects), Sigmoid pairwise loss yields better zero-shot Recall@K.
  - Dual-Backbone + Cross-Encoder Reranker: Highest top-10 accuracy on large GPU servers, but requires 3.5–6 GB RAM (causes severe macOS swap) and adds 300–800 ms latency per query.
- **Decision:** Use **`ViT-B-16-SigLIP` (`webli`)** as the primary single resident model on Apple `mps`, keeping `ViT-B-32` configurable via `.env` (`PRISM_MODEL_NAME`) for ablation benchmarks. Drop heavy Cross-Encoder reranking.

---

### ADR-003: Zero-Shot Composed Image Retrieval (Centered Geodesic SLERP vs. LERP vs. VLM Rewriting)
- **Status:** Accepted (Scheduled for Phase 2)
- **Context:** Pretrained VLM embeddings exhibit a **modality gap** (image and text vectors occupy separated cones on the unit hypersphere $\mathbb{S}^{D-1}$).
- **Trade-off Analysis:**
  - Naive LERP ($\operatorname{norm}(\alpha \hat{\mathbf{v}}_{\text{vis}} + (1-\alpha)\hat{\mathbf{v}}_{\text{txt}})$): Cuts chords through the hypersphere; image cone dominates until $\alpha < 0.25$.
  - **Modality-Gap Centered SLERP** (ECCV 2024): Centers text/image cone offset using $\bar{\boldsymbol{\mu}}_{\text{img}}$ persisted at index time, then performs geodesic spherical linear interpolation:
    $$\operatorname{SLERP}(\hat{\mathbf{v}}_{\text{vis}}, \hat{\mathbf{v}}_{\text{txt}}'; \alpha) = \frac{\sin(\alpha \Omega)}{\sin \Omega}\hat{\mathbf{v}}_{\text{vis}} + \frac{\sin((1 - \alpha)\Omega)}{\sin \Omega}\hat{\mathbf{v}}_{\text{txt}}'$$
    Zero extra RAM, `< 0.05 ms` compute, smooth linear $\alpha$-slider response.
  - Textual Inversion / VLM Query Rewriting (*Pic2Word*, *TaCIR*): Strong on complex spatial rewrites, but adds 1–3s latency or closed-API dependency.
- **Decision:** Adopt **Centered Geodesic SLERP** as default CIR composer, retaining LERP behind a flag for ablation comparison in the final report.

---

### ADR-004: Linguistic Negation Handling (Orthogonal Vector Rejection vs. Raw Subtraction)
- **Status:** Accepted (Scheduled for Phase 2)
- **Context:** Standard contrastive VLMs ignore linguistic negation (*"beach without people"* returns crowded beaches — NegBench / COCO-Confusion 2024–2025).
- **Trade-off Analysis:**
  - Raw subtraction ($\mathbf{q} - \beta \hat{\mathbf{v}}_{\text{neg}}$): Subtracts blindly even when $\mathbf{q} \perp \hat{\mathbf{v}}_{\text{neg}}$, risking semantic drift.
  - **Orthogonal Vector Rejection (Gram-Schmidt) + Auto Negation Parser**:
    $$\mathbf{q}_{\perp} = \operatorname{norm}\!\Big(\hat{\mathbf{q}} - \gamma \max\!\big(0, \hat{\mathbf{q}} \cdot \hat{\mathbf{v}}_{\text{neg}}\big)\hat{\mathbf{v}}_{\text{neg}} - \beta_{\text{rep}}\hat{\mathbf{v}}_{\text{neg}}\Big)$$
    Neutralizes projection onto the forbidden concept while preserving affirmative semantics; works with any backbone (including SigLIP).
  - Fine-tuned NegCLIP/ConCLIP: Tied to older `ViT-B-32` weights.
- **Decision:** Implement **Orthogonal Vector Rejection** paired with a lightweight query parser extracting `"without X"`, `"no X"`, and `"-keyword"` from the main search box as well as the dedicated Exclude Concept field.

---

### ADR-005: Zero-Shot Sketch-Based Image Retrieval (Dual Photo/Edge Index + Preprocessing)
- **Status:** Accepted (Part 1 in Phase 1, Part 2 in Phase 2)
- **Context:** Raw HTML5 canvas sketches are sparse binary strokes on white backgrounds (~97% white pixels), causing ViT models to retrieve minimalist white images instead of matching object geometry.
- **Trade-off Analysis:**
  - Direct raw canvas encoding: Fails due to thin `2–4px` stroke loss after `224x224` resize and white-background dominance.
  - **BBox Auto-Crop + Adaptive Stroke Dilation + Dual Photo/Edge-Contour Index + Domain-Shift Vector**: Uses the *same* resident SigLIP model offline to index structural edge maps (`edge_embeddings.npy`, ~3–6 MB) alongside RGB photos (`embeddings.npy`), adding `0 MB` extra model RAM.
  - Dedicated trained SBIR network (*StyleMeUp*, *Swin-SBIR*): Closed-set categories, +300 MB RAM, incompatible with unified Text+Sketch CIR space.
- **Decision:** Use **BBox Auto-Crop + Adaptive Stroke Dilation + Dual Photo/Edge-Contour Index** sharing the single SigLIP backbone.

---

### ADR-006: Hybrid Retrieval (Dense + BM25F via SRRF) & Interactive Diversification (Rocchio + MMR)
- **Status:** Accepted (Scheduled for Phase 2)
- **Context:** Dense VLMs miss exact proper nouns/tags; raw cosine scores differ across modalities (text–image `0.15–0.32` vs. image–image `0.60–0.92`); pure Top-K causes near-duplicate clutter during browsing.
- **Decision:**
  1. Combine Dense cosine with an **In-Memory BM25F** index over `title`, `caption`, `category`, `tags` using **Score-Reflected RRF (SRRF)** when text is active, plus query-adaptive score calibration.
  2. Upgrade Relevance Feedback with **Rocchio + MaxSim multi-positive affinity** and a toggleable **Top-100 Greedy MMR** diversity reranker (`< 0.8 ms` in NumPy).

---

### ADR-007: Index Structure & 8 GB M1 Serving Optimization
- **Status:** Accepted (Partially Implemented, Caching/Warmup in Phase 2)
- **Context:** Choosing between Exact Scan and ANN (HNSW/IVF-PQ) plus keeping UI responsive on 8 GB M1.
- **Decision:**
  1. **Exact BLAS Matrix Scan (`float32`) + Bitmask Pre-Filtering:** At `1,000 – 10,000` images, exact matrix multiply takes `< 0.4 ms` on Apple M1 AMX with 100% recall and zero HNSW graph-fragmentation under narrow facet filters. (Document scale-out threshold $N > 100\text{k} \rightarrow$ Filterable HNSW / Qdrant in report).
  2. **LRU Embedding Cache (SHA-256 keyed, `maxsize=256`):** Slider adjustments, facet toggles, and MMR switches run in `~1.5 ms` with `0 ms` model re-inference.
  3. **Background Lifespan Warmup + `asyncio.to_thread` + MPS Inference Lock:** Prevents cold-start stutter and protects Metal command buffers from concurrent request contention.

---

## 2. Resource Budget (Apple M1 8 GB Unified Memory)

| Component | Chosen Technique | Est. RAM (2,000 images) | Query Latency |
| :--- | :--- | :---: | :---: |
| VLM Backbone | `ViT-B-16-SigLIP` (`webli`) on `mps` | ~480 MB | `15 – 24 ms` (miss) |
| LRU Embedding Cache | SHA-256 LRU (`256` entries) | `< 2 MB` | **`< 0.05 ms` (hit)** |
| CIR & Negation | Centered Geodesic SLERP + Orthogonal Rejection | `0 MB` | `< 0.1 ms` |
| ZS-SBIR Pipeline | Crop + Dilation + Dual Photo/Edge Index | ~12 MB | `< 0.4 ms` |
| Hybrid Lexical | In-Memory BM25F + SRRF + Calibration | `< 3 MB` | `< 0.6 ms` |
| Feedback & Browsing | Rocchio/MaxSim + Top-100 Greedy MMR | `0 MB` | `< 0.8 ms` |
| **Total Backend** | FastAPI + MPS + Full Index | **`~560 – 650 MB`** | **`~20 ms` / `~1.5 ms` cached** |

---

## 3. Phased Implementation Roadmap (Target: 2026-12-31)

- **Phase 1 — Foundation & Test Harness (Done — 2026-12-26):**
  - Monorepo scaffold (`backend/`, `frontend/`, `scripts/`, `docs/`), typed Pydantic/TS contracts, `PersistentVectorStore`, `MultimodalQueryComposer`, `SketchPad`, `7/7` pytest + `tsc` + `vite build`.
- **Phase 2 — SOTA `RetrievalService` Core Upgrade (2026-12-27):**
  - Implement Centered SLERP, Orthogonal Vector Rejection + Negation Parser, Dual Photo/Edge-Contour SBIR indexing, In-Memory BM25F + SRRF, Rocchio/MaxSim + MMR, and LRU Cache + Background MPS Warmup + Threadpool Offload.
- **Phase 3 — Real Multi-Topic Dataset, SigLIP MPS Indexing & Quantitative Eval (2026-12-28):**
  - Install `torch` + `open-clip-torch` (`make setup-ml`), curate `600 – 1,200` real images across 8–10 sketch-friendly categories, build dual indexes on MPS, and run `scripts/evaluate_retrieval.py` for ablation metrics (`Recall@K`, `mAP@10`, latency).
- **Phase 4 — Interactive UI/UX & Browsing Polish (2026-12-29):**
  - Add MMR diversity toggle, 1-click query presets, `"Load More"` pagination, full-page drag-and-drop image search, Lightbox keyboard navigation (`← / → / Esc`), and diagnostics score breakdown.
- **Phase 5 — Report, Video Demo & Final Submission Package (2026-12-30 – 2026-12-31):**
  - Complete short report/slides (including Retrieval Core & AI Tools disclosure), record 2–3 min MP4 demo following `docs/DEMO_SCRIPT.md`, and verify clean extraction/execution of `dist/24125010.zip`.
