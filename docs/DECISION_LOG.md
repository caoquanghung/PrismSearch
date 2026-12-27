# Architecture Decision Log & Implementation Plan — PrismSearch (`24125010`)

- **Project:** PrismSearch — Interactive Multimodal Image Search Engine (CS419 Information Retrieval, HCMUS)
- **Target Hardware:** Apple M1 (8 GB Unified Memory, MPS acceleration)
- **Submission Deadline:** 2026-12-31 23:59 (`24125010.zip`)

This document records the architectural decisions, SOTA & open-source trade-off analyses, resource budgets, and phased implementation roadmap for `RetrievalService` and the full-stack application.

---

## 1. Architecture Decision Records (ADRs)

### ADR-001: Full-Stack Separation (FastAPI + React/Vite/TypeScript)
- **Status:** Accepted (Implemented in Phase 1)
- **Context:** The assignment requires an interactive interface for submitting multimodal queries and browsing results.
- **Decision:** **FastAPI (Python 3.12) + React 19 (Vite 6 + TypeScript + Tailwind CSS v4)**.
- **Rationale:** Smooth freehand drawing, live stroke triggers, slider fusion, responsive gallery browsing, and lightbox navigation require fine-grained client state without full-page reruns.

---

### ADR-002: Open-Source-First Embedded Retrieval Engine (`qdrant-client` Local Mode vs. Custom NumPy vs. Docker Servers)
- **Status:** Accepted (Supersedes custom-only vector/BM25/MMR plumbing for Phase 2)
- **Context:** The assignment explicitly states: *"You can use any open sources or APIs for retrieval core to run your system. Please state what you used."* However, two hard constraints apply: (1) Apple M1 8 GB RAM ceiling, and (2) graders run `24125010.zip` locally (requiring Docker/Java stacks like Marqo, Weaviate, Vespa, or vitrivr introduces 3.5–6 GB RAM overhead and grading friction).
- **Options Considered:**
  1. Hand-rolling custom NumPy VectorStore + custom BM25 + custom RRF + custom MMR from scratch (more surface area for edge-case bugs).
  2. **Embedded Qdrant (`qdrant-client` in Local Disk Mode: `QdrantClient(path="data/qdrant")`)** — zero Docker, pure `pip install qdrant-client`.
  3. Embedded `LanceDB` + `tantivy` (strong FTS, less unified multi-vector + Recommend + MMR API than Qdrant's `query_points`).
  4. Containerized `Marqo` / `Weaviate` / `Vespa` (rejected due to 4+ GB Docker RAM overhead).
- **Decision:** Adopt **Embedded Qdrant (`qdrant-client` Local Mode)** as the primary storage, filtering, hybrid fusion, recommendation, and MMR diversification core.
- **Rationale:** A single `prism_images` collection natively supports:
  - **Named Multi-Vectors:** `"photo"` (dense RGB), `"edge"` (dense structural contour), and `"bm25"` (`SparseVectorParams(modifier=Modifier.IDF)`).
  - **Universal `query_points` API:** Native `Filter` pre-filtering, `Prefetch` + `FusionQuery(Fusion.DBSF | Fusion.RRF)`, `RecommendQuery` (positive/negative IDs), and `NearestQuery(..., mmr=models.Mmr(...))` in `< 40 MB` RAM with zero external daemons.

---

### ADR-003: Vision-Language Backbone (`ViT-B-16-SigLIP` via `open_clip_torch`)
- **Status:** Accepted (Target for Phase 2–3)
- **Decision:** Use **`open_clip_torch` with `ViT-B-16-SigLIP` (`webli`, 768-D)** on Apple `mps` as the primary single resident model (~480 MB RAM), keeping `ViT-B-32` (and optional `miccunifi/SEARLE` `torch.hub` textual-inversion adapter) configurable via `.env` for ablation benchmarks. Drop heavy Cross-Encoder rerankers to stay safely under the 8 GB RAM budget.

---

### ADR-004: Zero-Shot Composed Image Retrieval (Centered Geodesic SLERP + Optional `SEARLE`)
- **Status:** Accepted (Scheduled for Phase 2)
- **Context:** Image and text vectors occupy offset cones on $\mathbb{S}^{D-1}$ (*modality gap*).
- **Decision:** Default to **Modality-Gap Centered Geodesic SLERP** (ECCV 2024) in `MultimodalQueryComposer` (`0 MB` extra RAM, `< 0.05 ms`, works on `SigLIP`), with LERP and optional `SEARLE` (`torch.hub`, ~15 MB MLP on `ViT-B/32`) available for comparison:
  $$\operatorname{SLERP}(\hat{\mathbf{v}}_{\text{vis}}, \hat{\mathbf{v}}_{\text{txt}}'; \alpha) = \frac{\sin(\alpha \Omega)}{\sin \Omega}\hat{\mathbf{v}}_{\text{vis}} + \frac{\sin((1 - \alpha)\Omega)}{\sin \Omega}\hat{\mathbf{v}}_{\text{txt}}'$$

---

### ADR-005: Linguistic Negation Handling (Orthogonal Vector Rejection + Auto Negation Parser)
- **Status:** Accepted (Scheduled for Phase 2)
- **Context:** Contrastive VLMs fail on prompts like *"beach without people"* (NegBench 2024–2025).
- **Decision:** Parse `"without X"`, `"no X"`, and `"-keyword"` automatically (alongside the explicit Exclude Concept input) and apply **Gram-Schmidt Orthogonal Vector Rejection** prior to querying Qdrant:
  $$\mathbf{q}_{\perp} = \operatorname{norm}\!\Big(\hat{\mathbf{q}} - \gamma \max\!\big(0, \hat{\mathbf{q}} \cdot \hat{\mathbf{v}}_{\text{neg}}\big)\hat{\mathbf{v}}_{\text{neg}} - \beta_{\text{rep}}\hat{\mathbf{v}}_{\text{neg}}\Big)$$

---

### ADR-006: Zero-Shot Sketch-Based Image Retrieval (`opencv-python-headless` + `perfect-freehand` + Dual `photo`/`edge` Vectors)
- **Status:** Accepted (Scheduled for Phase 2 & Phase 4)
- **Decision:**
  1. **Frontend:** Use **`perfect-freehand`** (~4 KB) for smooth tapered ink drawing on `SketchPad`.
  2. **Backend Preprocessing:** Use **`opencv-python-headless`** for ink bounding-box crop, adaptive morphological stroke dilation (preserving thin lines across `16x16` ViT patches), and Canny structural edge-contour extraction during offline indexing.
  3. **Retrieval:** Store offline edge embeddings in Qdrant's `"edge"` named vector using the *same* SigLIP encoder (`0 MB` extra model RAM) and fuse `"photo"` + `"edge"` prefetches via `Fusion.DBSF` on sketch queries.

---

### ADR-007: Low-RAM Serving Performance (LRU Cache + Background MPS Warmup + Threadpool Offload)
- **Status:** Accepted (Scheduled for Phase 2)
- **Decision:**
  1. **SHA-256 Keyed LRU Embedding Cache (`maxsize=256`):** Dragging the CIR $\alpha$ slider, toggling Qdrant `Mmr` diversity, or switching facet filters skips VLM re-inference (`0 ms` GPU, `~2–4 ms` total round-trip).
  2. **Background Lifespan Warmup + `asyncio.to_thread` + MPS Lock:** Ensures instant FastAPI startup, non-blocking `/media/*` serving, and thread-safe Apple Metal execution.

---

## 2. Resource Budget (Apple M1 8 GB Unified Memory)

| Component | Open-Source / Technique | Est. RAM (2,000 images) | Query Latency |
| :--- | :--- | :---: | :---: |
| VLM Backbone | `open_clip_torch` (`ViT-B-16-SigLIP` on `mps`) | ~480 MB | `15 – 24 ms` (miss) |
| Embedded Vector & Hybrid DB | `qdrant-client` Local (`photo` + `edge` + `bm25` IDF) | ~35 MB | `1.5 – 3.5 ms` |
| Sketch & Edge Processing | `opencv-python-headless` + `perfect-freehand` | `< 10 MB` | `< 1.0 ms` |
| Query Math & LRU Cache | Centered SLERP + Orthogonal Rejection + 256-LRU | `< 2 MB` | `< 0.1 ms` (hit) |
| **Total Backend Process** | FastAPI + SigLIP MPS + Embedded Qdrant | **`~580 – 660 MB`** | **`~22 ms` / `~3 ms` cached** |

---

## 3. Phased Implementation Roadmap (Target: 2026-12-31)

- **Phase 1 — Foundation, Typed Contracts & GitHub Setup (Done — 2026-12-26/27):**
  - Monorepo scaffold, FastAPI + React/TS contracts, unit/API test harness, GitHub repository (`caoquanghung/PrismSearch`).
- **Phase 2 — Open-Source SOTA `RetrievalService` Integration (2026-12-27):**
  - Integrate `qdrant-client` (Local Mode multi-vector `photo` + `edge` + sparse `Modifier.IDF` BM25, `Fusion.DBSF`/`RRF`, `RecommendQuery`, `Mmr`) and `opencv-python-headless`; upgrade `composer.py` with Centered SLERP + Orthogonal Rejection + Negation Parser; add LRU Embedding Cache + Background MPS Warmup.
- **Phase 3 — Real Multi-Topic Dataset, SigLIP MPS Indexing & Quantitative Benchmark (2026-12-28):**
  - Install `torch` + `open-clip-torch` (`make setup-ml`), collect `600 – 1,200` real images across 8–10 sketch-friendly categories, populate `data/qdrant/`, and run `scripts/evaluate_retrieval.py` (`Recall@K`, `mAP@10`, latency ablations).
- **Phase 4 — Interactive UI Polish with `perfect-freehand` & Browsing Controls (2026-12-29):**
  - Upgrade `SketchPad.tsx` with `perfect-freehand`, add MMR Diversity control, 1-click query presets, `"Load More"` pagination, global drag-and-drop image query, and Lightbox keyboard navigation.
- **Phase 5 — Report, Video Demo & Final Submission Package (2026-12-30 – 2026-12-31):**
  - Finalize short report/slides (declaring Embedded Qdrant + OpenCLIP SigLIP + OpenCV Retrieval Core and AI Tools Disclosure), record 2–3 min MP4 demo, and verify clean `dist/24125010.zip`.
