# Data & Embedded Qdrant Index Layout

- `raw/` — Source image files (`*.jpg`, `*.png`, `*.webp`) served statically under `/media/`.
- `thumbnails/` — Compressed `480px` WebP thumbnails served under `/thumbnails/` for fast grid/tunnel loading.
- `processed/manifest.jsonl` — One JSON object per indexed image (`id`, `filename`, `title`, `category`, `tags`, `width`, `height`, `aspect_bucket`, `dominant_color`, `palette`, `source_url`, `author`).
- `qdrant/` — Embedded Qdrant (`QdrantClient(path="data/qdrant")`) persistent storage holding collection `prism_images` (`photo` + `edge` dense cosine vectors + `bm25` sparse `Modifier.IDF` vectors + payload metadata) and `index_meta.json` (with `image_centroid` for Modality-Gap Centered SLERP).

> Reproducible artifacts (`raw/*`, `thumbnails/*`, `processed/*`, `qdrant/`) are excluded from git and `<StudentID>.zip` by default, and regenerated via `make dataset-local && make index` (or mounted pre-built on Kaggle).
