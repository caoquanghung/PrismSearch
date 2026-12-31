# Kịch Bản Quay Video Demo — PrismSearch (`24125010`)

> **Thời lượng mục tiêu:** `2:30 – 3:00` (1080p 60fps trên Mac nối Kaggle `2×T4` Backend `25,000` ảnh Flickr30k).  
> **Trạng thái kiểm chứng:** 100% truy vấn, nét vẽ mẫu, ảnh mẫu và tốc độ bên dưới đã được **chạy test thực tế không lỗi** trên server `25,000` ảnh (`ViT-SO400M-14-SigLIP-384` + `Qwen2.5-VL-3B` + `Embedded Qdrant Hot-Cache`).

---

## 0. Checklist Chuẩn Bị (30 giây trước khi bấm Record)

1. Giữ tab Kaggle `notebook2-CS419-IR` ở trạng thái đang chạy (không đóng tab).
2. Mở `http://127.0.0.1:5173` (đã nhấn `Cmd + R` tải bản UI mới nhất có **Pick from Dataset** trong tab **Image**).
3. Kiểm tra thanh **Top Bar**:
   - Badge **`KAGGLE`** màu vàng
   - Model `openclip:ViT-SO400M-14-SigLi...` + **`CUDA:0`**
   - Số lượng ảnh: **`25000`**
   - Nút **`VLM Rewrite`** đang ở trạng thái **TẮT** (màu xám) để các cảnh đầu phản hồi chỉ `~3–20 ms`.
4. *(Tùy chọn cho cảnh kéo-thả)* Mở sẵn 1 cửa sổ Finder nhỏ ở thư mục `demo/sample_queries/` chứa 3 ảnh thật đã xuất sẵn từ dataset:
   - `dog_beach.jpg` (`fk-08957`)
   - `mountain_sunset.jpg` (`fk-09951`)
   - `city_street_bike.jpg` (`fk-19819`)

---

## Scene 1 (0:00 – 0:25) — Tổng Quan Hệ Thống & Interactive Facet Browsing

- **Thao tác:**
  1. Rê chuột giới thiệu nhanh **Top Bar**: Dual-Profile (`KAGGLE`), `ViT-SO400M-14-SigLIP-384` trên `CUDA:0`, `25,000` ảnh Flickr30k, và nút **Kaggle Tunnel** cho phép chuyển đổi giữa Local Backend và Kaggle GPU.
  2. Ở mục **Interactive Facet Filters** (góc dưới bên trái): chọn màu **Blue** + Orientation **Landscape**.
  3. Cuộn lưới ảnh xuống và bấm **Load More** để trình diễn phân trang (`offset`).
  4. Bấm **Reset** về trạng thái ban đầu.
- **Kết quả kỳ vọng:** Lọc ra `975` ảnh ngang tông xanh trong `~8 ms`, tải trang kế tiếp tức thì.

---

## Scene 2 (0:25 – 0:55) — Semantic Text Search, Phủ Định (Orthogonal Negation) & MMR Diversity

- **Thao tác:**
  1. Nhập `golden sunset mountain lake` (hoặc bấm 1-click preset) → bấm **Search Images**.
     - *Điểm nhấn:* Ra ngay ảnh núi hoàng hôn & hồ (`~18 ms`), hiển thị badge `text` + `bm25_dbsf` (Hybrid Dense + BM25).
  2. Nhập câu có phủ định trực tiếp: `sunny ocean beach without people -crowd` → bấm **Search Images**.
     - *Điểm nhấn:* Chỉ vào thanh Diagnostics hiển thị badge **`orthogonal_neg(2)`** và dòng **`Rejected: -crowd, -people`** (giải thích giải quyết điểm mù phủ định của CLIP/SigLIP bằng Gram-Schmidt Orthogonal Vector Rejection).
  3. Kéo thanh **Result Diversity (Qdrant MMR)** sang **`60% Diverse`**.
     - *Điểm nhấn:* Kết quả tự động đa dạng hóa góc chụp (`~3 ms` nhờ **`cache`** hit trên Top Bar).
  4. Mở nhanh ngăn **Retrieval Engine Controls** cho thấy hỗ trợ chuyển trực tiếp `DBSF / RRF / Dense`, `SLERP / LERP`, `Dual Edge-SBIR`, rồi đóng lại và bấm **Reset**.

---

## Scene 3 (0:55 – 1:30) — Freehand Sketch Search (Dual-Edge SBIR) & Sketch + Text CIR

- **Thao tác:**
  1. Chuyển sang tab **Sketch** (sử dụng thư viện nét mực mượt `perfect-freehand`).
  2. **Vẽ nhanh chiếc xe đạp (5 nét, ~4 giây):**
     - Vẽ 2 vòng tròn bánh xe bên trái và phải.
     - Kẻ khung tam giác nối 2 tâm bánh + yên + ghi đông.
     - *Kết quả đã kiểm chứng:* Nhấc bút là tự động truy vấn (`~90 ms`, hiện badge `sketch` + `edge_sbir`) → **Top-3 đều trả về ảnh người đi xe đạp** trong 25,000 ảnh!
  3. Bấm **Clear** (thùng rác) → chọn màu xanh dương vẽ 2 nét sóng ngang, màu đen vẽ thân thuyền, màu đỏ vẽ cánh buồm tam giác → gõ thêm chữ `sunset ocean` vào ô **Modification / Composed Prompt (CIR)** → bấm **Run Composed Search**.
     - *Kết quả đã kiểm chứng:* Chế độ **Composed Sketch + Text** (`~19 ms`) trả về ngay ảnh thuyền/cano trên mặt nước lúc hoàng hôn!

---

## Scene 4 (1:30 – 2:05) — Image-to-Image Retrieval (Từ Ảnh Dataset) & Lightbox Navigation

- **Thao tác:**
  1. Bấm **Reset**, chuyển sang tab **Image**.
  2. **Cách 1 — Chọn trực tiếp từ Dataset ngay trong UI:** Trong hộp **Pick from Dataset (1-click search)**, bấm **Shuffle** để xem ảnh ngẫu nhiên từ kho 25,000 ảnh, sau đó **click vào 1 ảnh mẫu** → hệ thống tự gắn làm *Catalog Visual Anchor* và trả về ảnh tương tự trong **`~1.5 ms`**!
  3. **Cách 2 — Kéo-thả ảnh toàn trang (Global Drag-and-Drop):** Kéo file `demo/sample_queries/dog_beach.jpg` từ Finder thả vào giữa màn hình (hiện overlay *"Drop image to search visually"*) → trả về hàng loạt ảnh chó Golden Retriever chạy trên bãi biển (`score ~0.92`).
  4. Click vào ảnh `#1` mở **Lightbox** → nhấn phím **`→` / `←`** trên bàn phím để duyệt mượt giữa các ảnh, chỉ vào **Resolution, Color Palette, Tags**, rồi bấm nút **Use as CIR Anchor (+ Text)** ngay trong Lightbox.

---

## Scene 5 (2:05 – 2:55) — Composed Image Retrieval (SLERP & Vietnamese VLM Rewrite) + Relevance Feedback

- **Thao tác:**
  1. **5A. Geometric SLERP CIR (Siêu nhanh `~19 ms`):**
     - Với ảnh chó chạy trên bãi biển đang làm Anchor, gõ `running in winter snow` vào ô Prompt → kéo thanh **SLERP Balance ($\alpha$)** về khoảng `45%` → bấm **Run Composed Search**.
     - *Kết quả đã kiểm chứng:* Ảnh `#1` chuyển ngay thành **chó chạy trong tuyết mùa đông vẫn đang ngậm gậy** (giữ nguyên chủ thể + chuyển đổi bối cảnh mượt mà!).
  2. **5B. AI Smart Rewrite tiếng Việt (`Qwen2.5-VL-3B` trên GPU `cuda:1`):**
     - Kéo thả `demo/sample_queries/city_street_bike.jpg` (đường phố ban ngày) → bấm bật nút **`VLM Rewrite`** (sáng màu vàng) → gõ tiếng Việt:
       ```text
       chuyển sang ban đêm có đèn neon, không có ô tô
       ```
     - Bấm **Run Composed Search** (đợi ~3–4s lần đầu, các lần sau `0 ms` cache).
     - *Kết quả đã kiểm chứng:* Diagnostics hiện `Rewritten: "night city with neon lights, no cars"` | `Rejected: -daytime, -cars` → trả về các con phố đêm ngập đèn neon không có xe hơi! *(Bấm tắt lại `VLM Rewrite`).*
  3. **5C. Interactive Relevance Feedback (`👍 / 👎`):**
     - Bấm **Reset** (hoặc ngay trên lưới ảnh), bấm **`👍`** trên 2 ảnh ưng ý và **`👎`** trên 1 ảnh không muốn → hệ thống tự động lọc & xếp hạng lại theo vector sở thích (`qdrant_recommend`, `~1.5 ms`).

---

## Lưu ý tránh lỗi lúc quay
- Sau khi vẽ Sketch, chờ `~0.1s` để ảnh trả về xong rồi mới nói tiếp.
- Nếu muốn cảnh **VLM Rewrite** chạy trong `0.1s` lúc quay thật, hãy bấm chạy thử câu `"chuyển sang ban đêm có đèn neon, không có ô tô"` **1 lần trước khi bấm Record** để câu đó nằm sẵn trong LRU Cache!
