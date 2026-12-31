# Report / Slide Deck Outline (`24125010`)

> Required by Assignment Rubric:
> 1. What the system does
> 2. How to use it
> 3. Which Retrieval Core is used
> 4. Which AI tools were used and for what purpose

## Slide / Section 1 — Problem & System Overview
- **Goal**: Interactive visual search interface overcoming single-modality limitations (when keywords can't describe spatial layout, or when a sketch/photo needs semantic modification).
- **Supported Query Modes**:
  1. **Semantic Text Search** (*"misty pine forest in autumn"*)
  2. **Freehand Sketch Search (SBIR)** via interactive HTML5 canvas with automatic stroke bounding-box normalization
  3. **Image-to-Image Similarity** (upload reference photo or click *Similar* on any card)
  4. **Composed Image Retrieval (CIR)**: Visual Anchor (Sketch or Photo) + Modification Text + $\alpha$ balance slider + Negative Concept Subtraction (`-β · v_neg`)
  5. **Interactive Browsing**: Rocchio Relevance Feedback (`👍 / 👎`) + Dominant Color, Category, and Orientation facets

## Slide / Section 2 — System Architecture & Retrieval Core
- **Retrieval Core**:
  - `open_clip_torch` (`ViT-B-32` pretrained on `laion2b_s34b_b79k`, 512-D unit embeddings, Apple M1 MPS acceleration).
  - Persistent disk index (`embeddings.npy` + `records.jsonl`) with sub-millisecond exact cosine similarity (`S = E @ q`) and boolean facet masking.
- **Why Vector Arithmetic + Negative Subtraction?**
  - Standard CLIP struggles with linguistic negation (*"beach without people"*). Separating positive query signal and explicit negative concept subtraction (`q = q_base - β·v_neg`) shifts the query vector away from unwanted visual concepts cleanly on the unit hypersphere.

## Slide / Section 3 — How to Use the Interface (User Walkthrough)
1. **Setup**: `make setup && make setup-ml && make index`, then `make backend` & `make frontend`.
2. **Enter Query**: Type text, draw a sketch on the canvas, upload a photo, or combine sketch/photo + modification text and adjust the $\alpha$ slider.
3. **Browse & Refine**: Filter by color swatch / orientation / category, inspect high-res details in Lightbox, click **Modify** to pivot into CIR, or click `👍 / 👎` for Rocchio query refinement.

## Slide / Section 4 — AI Tools Disclosure
| Tool | Purpose in Development | Human Verification & Ownership |
|------|------------------------|--------------------------------|
| **Google Antigravity** | Project architecture scaffolding (FastAPI + React/Vite/TS), boilerplate API schemas, initial HTML5 canvas component, test suite scaffolding, and documentation templates. | Verified mathematical formulation of L2-normalized CIR fusion & Rocchio feedback, curated dataset & MPS memory batching on 8GB M1, tuned UI interactions, and recorded final demo. |
