# Video Demo Script (2:00 – 2:45)

> Rubric requirement: *"Video demo showing how a user enters a query and browses the search results."*

1. **0:00 – 0:20 | Intro & Browse Mode**
   - Open `http://127.0.0.1:5173`. Point out the live status badge in the top bar (OpenCLIP `ViT-B-32`, `mps` device, total indexed images, query latency in ms).
   - Click two **Color Swatches** and an **Orientation** filter (`Landscape`) to demonstrate instant interactive facet browsing, then click **Reset**.
2. **0:20 – 0:55 | Semantic Text Search + Negative Concept Subtraction**
   - Enter a natural language query (e.g., *"mountain lake at sunset"*). Show top ranked hits and click one card to open the **Detail Lightbox** (cosine score, resolution, tags, dominant color).
   - Add an **Exclude Concept** (e.g., *"snow"* or *"trees"*) and re-run to show how vector subtraction shifts the retrieved results.
3. **0:55 – 1:35 | Freehand Sketch Search (SBIR)**
   - Switch to the **Sketch** tab. Draw a quick horizon + triangle mountain or arch/skyline silhouette using 2 colors.
   - Show live retrieval updating on stroke completion, and demonstrate Undo / Brush size.
4. **1:35 – 2:20 | Composed Image Retrieval (CIR) + Rocchio Feedback**
   - Click **Modify** (`Wand2` icon) on any result card -> it pins as the **Catalog Visual Anchor**.
   - Type a modification prompt (e.g., *"at night with purple neon lights"* or *"golden autumn tones"*), adjust the **Composed Fusion ($\alpha$) slider**, and run Composed Search.
   - Click `👍` on two favorite hits and `👎` on an unwanted hit to show **Rocchio Relevance Feedback** refining the ranking in real time.
