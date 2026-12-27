# PrismSearch — Interactive Multimodal Image Search Interface

**Student:** Cao Quang Hung  
**Student ID:** `24125010`  
**Course:** CS419 — Information Retrieval (HCMUS)

PrismSearch is an interactive multimodal image retrieval system designed for **Text-to-Image**, **Sketch-Based Image Retrieval (SBIR)**, **Composed Image Retrieval (CIR: Visual Anchor + Modification Text)**, **Negative Concept Vector Subtraction**, and **Interactive Rocchio Relevance Feedback**, paired with facet browsing over dominant colors, categories, and aspect ratios.

---

## 1. Architecture Overview

- **Retrieval Core (`backend/app/core/`)**:
  - **Shared Multimodal Latent Space**: OpenCLIP (`ViT-B-32` / `laion2b_s34b_b79k`, configurable to SigLIP) running natively on **Apple Silicon MPS** (or CUDA/CPU) with a zero-download deterministic fallback (`MockMultimodalEncoder`) for instant unit tests and offline verification.
  - **Sketch Domain-Gap Preprocessor (`preprocess.py`)**: Composites transparent HTML5 canvas PNGs onto pure white, detects non-white stroke bounding boxes, and symmetrically frames doodles into square canvases prior to ViT encoding.
  - **Composable Query Arithmetic (`composer.py`)**:
    $$\hat{\mathbf{q}} = \operatorname{norm}\!\Big(\alpha \hat{\mathbf{v}}_{\text{vis}} + (1 - \alpha)\hat{\mathbf{v}}_{\text{txt}} - \beta \hat{\mathbf{v}}_{\text{neg}} + \gamma_+ \bar{\mathbf{v}}_{\text{pos}} - \gamma_- \bar{\mathbf{v}}_{\text{neg\_fb}}\Big)$$
  - **Persistent Disk Vector Store (`vector_store.py`)**: Atomic L2-normalized `float32` matrix (`embeddings.npy`) + aligned `records.jsonl` + `index_meta.json` for sub-millisecond exact cosine ranking and structured facet filtering.
- **API Server (`backend/app/api/`)**: FastAPI + Pydantic v2 serving `/api/search`, `/api/search/similar/{id}`, `/api/catalog/*`, `/api/health`, and `/media/*`.
- **Interactive Frontend (`frontend/`)**: React 19 + Vite 6 + TypeScript + Tailwind CSS v4 featuring an HTML5 pointer-capture SketchPad (brush, color palette, eraser, undo stack), Composed Fusion ($\alpha$) slider, negative prompt subtraction, Rocchio like/dislike refinement, facet filters, and an inspection Lightbox.

---

## 2. Quick Start

### Prerequisites
- **Python 3.11+** (`3.12` recommended) and `uv` (or `pip`)
- **Node.js 20+** and `npm`

### Option A — Instant Offline Smoke Run (0 MB Model Download)

```bash
# 1. Create Python venv, install core backend + test packages, and install frontend dependencies
make setup

# 2. Seed 12 synthetic demo images and build persistent mock vector index
make seed
make index-mock

# 3. Start backend (Terminal 1) and frontend (Terminal 2)
make backend
make frontend
```

Open `http://127.0.0.1:5173` in your browser.

### Option B — Full Semantic Multimodal Retrieval (`local` Profile: SigLIP + Embedded Qdrant)

```bash
# 1. Install PyTorch + OpenCLIP + Transformers
make setup-ml

# 2. Download real multi-topic Creative Commons photos (10 sketch-friendly categories)
make dataset-local
# or import your own folder: .venv/bin/python scripts/download_dataset.py --import-dir /path/to/photos

# 3. Build Embedded Qdrant multi-vector index (photo + edge contour + sparse BM25 IDF)
make index

# 4. (Optional) Run quantitative retrieval ablation benchmark
make eval

# 5. Run backend & frontend
make backend
make frontend
```

### Option C — Kaggle `2×T4` SOTA Profile (`ViT-SO400M-14-SigLIP-384` + `Qwen2.5-VL-3B`)

1. Run [notebooks/01_kaggle_build_qdrant_index.ipynb](notebooks/01_kaggle_build_qdrant_index.ipynb) on Kaggle (`GPU T4 x2`) to index up to 25k–30k images (e.g. Flickr30k) and publish the output as a Kaggle Dataset.
2. Run [notebooks/02_kaggle_prism_server.ipynb](notebooks/02_kaggle_prism_server.ipynb) to expose FastAPI over a Cloudflare HTTPS Quick Tunnel.
3. Run `VITE_API_BASE_URL=https://<your-tunnel>.trycloudflare.com make frontend` locally.

---

## 3. Running Verification Tests & Packaging Submission

```bash
# Run backend pytest suite + frontend TypeScript compiler check
make test

# Build clean <StudentID>.zip in dist/24125010.zip
make package
```

---

## 4. Disclosure of Retrieval Core & AI Tools Used (Assignment Rubric)

- **Retrieval Core**:
  - **Embedded Qdrant (`qdrant-client` Local Mode)** multi-vector hybrid store (`photo` + `edge` cosine dense vectors + `bm25` sparse vector with `Modifier.IDF`), `Fusion.DBSF`/`RRF`, `RecommendQuery`, and native `Mmr` diversity reranking.
  - **OpenCLIP (`open_clip_torch`)** pretrained **`ViT-B-16-SigLIP`** (`webli`, 768-D, local profile) and **`ViT-SO400M-14-SigLIP-384`** (`webli`, 1152-D, Kaggle profile), paired with **OpenCV (`opencv-python-headless`)** Canny contour extraction, **Geodesic SLERP** CIR fusion, **Gram-Schmidt Orthogonal Vector Rejection** for linguistic negation, and optional **`Qwen2.5-VL-3B-Instruct`** query rewriting.
- **AI Development Tools Used**:
  - **Google Antigravity (AI Coding Assistant)**: Used to scaffold the FastAPI + React/TypeScript project architecture, integrate Embedded Qdrant + SigLIP + OpenCV pipelines, design typed API contracts, implement unit/integration test harnesses, and structure documentation outlines. All retrieval logic, multimodal fusion formulations, dataset pipelines, and UI workflows were reviewed and verified locally.

---

## 5. Architecture Decision Log & Roadmap

All architectural trade-offs, SOTA & open-source retrieval design choices (Dual-Profile Local + Kaggle 2×T4, Embedded Qdrant, Centered SLERP, Orthogonal Negation, Dual Photo/Edge SBIR, Hybrid DBSF/RRF, MMR), and the 5-phase roadmap are documented in [docs/DECISION_LOG.md](docs/DECISION_LOG.md).
