# Data & Persistent Vector Index Layout

- `raw/` — Source image files (`*.jpg`, `*.png`, `*.webp`) served statically under `/media/`.
- `processed/manifest.jsonl` — One JSON object per indexed image (`id`, `filename`, `title`, `category`, `tags`, `width`, `height`, `aspect_bucket`, `dominant_color`, `palette`, `source_url`, `author`).
- `index/embeddings.npy` — L2-normalized `float32` embedding matrix of shape `(N, D)`.
- `index/index_meta.json` — Index generation metadata (`encoder_id`, `embedding_dim`, `count`, `created_at`).

> Reproducible artifacts (`raw/*`, `processed/*`, `index/*`) are excluded from git and `<StudentID>.zip` (or bundled as a compact subset) and regenerated via `scripts/seed_demo_data.py`, `scripts/download_dataset.py`, and `scripts/build_index.py`.
