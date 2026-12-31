# PrismSearch — Interactive Multimodal Image Search System

**Student:** Cao Quang Hung  
**Student ID:** `24125010`  
**Course:** CS419 — Information Retrieval (HCMUS)

PrismSearch is an interactive multimodal image retrieval system supporting **Hybrid Dense–Sparse Text Search (DBSF/RRF)**, **Linguistic Negation (Gram-Schmidt Orthogonal Rejection)**, **Zero-Shot Dual-Edge Sketch Retrieval (SBIR)**, **Image-to-Image Similarity**, **Composed Image Retrieval (Geodesic SLERP + Opt-in `Qwen2.5-VL-3B`)**, **Greedy MMR Diversity**, and **Interactive Rocchio Relevance Feedback**.

---

## 1. Repository & Submission Layout (3 Top-Level Folders)

```text
24125010/
├── src/                  # Source code, notebooks, scripts, docs, Makefile, README.md
│   ├── backend/          # FastAPI API + RetrievalService (SigLIP + Embedded Qdrant + Hot-Cache)
│   ├── frontend/         # React 19 + Vite 6 + TypeScript + Tailwind CSS v4 + perfect-freehand
│   ├── scripts/          # Dataset ingestion, Qdrant indexing, evaluation, report/slide/ZIP builders
│   ├── notebooks/        # Kaggle 2×T4 index builder & Cloudflare tunnel server notebooks
│   ├── docs/             # Architecture Decision Log (DECISION_LOG.md) & Demo Script
│   └── data/             # Runtime data folder (populated locally via make seed / make dataset-local)
├── demo/                 # Recorded H.264 video demo (PrismSearch_demo.mp4)
└── report/               # Formal Academic Report PDF (LNCS LaTeX), 16:9 Slide Deck PDF, LaTeX source
```

---

## 2. Quick Start (Run all commands from inside `src/`)

### Prerequisites
- **Python 3.12** (`3.11+` supported) and `uv` (or `pip`)
- **Node.js 20+** and `npm`
- **Zero Docker required**

```bash
cd src
```

### Option A — Instant Offline Smoke Run (0 MB Model Download)

```bash
# 1. Create Python 3.12 venv (src/.venv), install core backend + test packages & frontend deps
make setup

# 2. Seed 12 synthetic demo images and build persistent Embedded Qdrant mock index
make seed && make index-mock

# 3. Start backend (Terminal 1 -> :8000) and frontend (Terminal 2 -> :5173)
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

# 5. Run backend (Terminal 1) & frontend (Terminal 2)
make backend
make frontend
```

### Option C — Kaggle `2×T4` SOTA Profile (`ViT-SO400M-14-SigLIP-384` + `Qwen2.5-VL-3B`)

1. Run [notebooks/01_kaggle_build_qdrant_index.ipynb](notebooks/01_kaggle_build_qdrant_index.ipynb) on Kaggle (`GPU T4 x2`) to index up to 25,000 Flickr30k images and export `prism_qdrant_bundle`.
2. Run [notebooks/02_kaggle_prism_server.ipynb](notebooks/02_kaggle_prism_server.ipynb) to expose FastAPI over a Cloudflare HTTPS Quick Tunnel.
3. Run `make frontend` locally, click **Local API / Kaggle Tunnel** (top-right), paste the `https://*.trycloudflare.com` URL, and click **Apply Endpoint**.

---

## 3. Running Verification Tests & Packaging Submission

```bash
# Run backend pytest suite (10 tests) + frontend TypeScript compiler check
make test

# Build clean <StudentID>.zip with strictly src/, demo/, report/ in ../dist/24125010.zip
make package
```

---

## 4. Disclosure of Retrieval Core & AI Tools Used (Assignment Rubric)

- **Open-Source Retrieval Core**:
  - **OpenCLIP (`open_clip_torch`)** pretrained **`ViT-B-16-SigLIP`** (`webli`, 768-D, `local` profile) and **`ViT-SO400M-14-SigLIP-384`** (`webli`, 1152-D FP16, `kaggle` profile).
  - **Embedded Qdrant (`qdrant-client` Local Mode)** multi-vector disk persistence (`photo` + `edge` cosine dense vectors + `bm25` sparse vector with `Modifier.IDF`) hydrated at startup into our FP16 PyTorch/BLAS `_HotInMemoryIndex` (`< 4 ms` ranking on 25,000 images).
  - **OpenCV (`opencv-python-headless`)** + **`perfect-freehand`** for sketch bounding-box cropping, adaptive dilation, and offline Canny contour proxies.
  - **Transformers (`Qwen/Qwen2.5-VL-3B-Instruct`)** optional `cuda:1` CIR query rewriter, plus custom NumPy implementations of **Geodesic SLERP**, **Gram-Schmidt Orthogonal Negation**, **Vectorized DBSF/RRF**, and **Greedy MMR**.
- **AI Development Tools Used**:
  - **Google Antigravity (AI Coding Assistant)**: Used to scaffold the FastAPI + React/TypeScript monorepo, integrate Embedded Qdrant + Hot-Cache + SigLIP + OpenCV pipelines, design typed API contracts, implement unit/integration tests (`10/10`), automate Playwright demo recording, and typeset the LaTeX report and slide deck. All architectural trade-off decisions ([docs/DECISION_LOG.md](docs/DECISION_LOG.md)), Kaggle `2×T4` 25k execution, mathematical audits, and empirical checks were directed and verified by the student author.
