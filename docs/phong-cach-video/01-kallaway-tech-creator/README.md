# 01 · Kallaway Style (Dark Tech Creator)

> **"Sang trọng, hiện đại, đậm chất công nghệ và lôi cuốn thị giác ngay từ giây đầu tiên."**

![Demo Kallaway](demo-kallaway.png)

---

## 1. Cảm Hứng & Định Vị Phong Cách
- **Cảm hứng:** Được chuẩn hóa từ phong cách video ngắn của các nhà sáng tạo công nghệ hàng đầu thế giới (như Kallaway, Alex Hormozi phiên bản hiện đại, AI educators).
- **Cảm xúc mang lại:** Chuyên gia, uy tín, công nghệ cao, kiến thức cô đọng, sắc nét.
- **Phù hợp nhất cho:** 
  - Chia sẻ công nghệ, lập trình, công cụ AI, SaaS.
  - Bài học kinh doanh, khởi nghiệp, tài chính số.
  - Video hướng dẫn chuyên gia (Tips & Tricks, How-to).

---

## 2. Bảng Màu Nhận Diện (Color Palette)

| Vai trò | Tên màu | Mã HEX / CSS | Ứng dụng |
|---|---|---|---|
| **Nền Canvas** | Dark Navy / Black | `#0B0F19` | Phông nền tối sâu thẳm, loại bỏ phân tâm |
| **Vầng sáng hắt** | Cyan Aurora Glow | `#37BDF8` (`#38bdf8`) | Vệt sáng neon mờ hắt từ dưới lên tạo chiều sâu 3D |
| **Thẻ đồ họa** | Glassmorphism | `rgba(255,255,255,0.08)` | Kính mờ phủ nhẹ, viền sáng mảnh `rgba(255,255,255,0.18)` |
| **Chữ chính** | Pure White | `#FFFFFF` | Lời thoại thường, tiêu đề lớn |
| **Điểm nhấn 1** | Warning Orange | `#F09025` | Con số, phần trăm, từ khóa hành động (CTA) |
| **Điểm nhấn 2** | Tech Cyan | `#37BDF8` | Tên công cụ, khái niệm AI, tính năng cốt lõi |
| **Điểm nhấn 3** | Danger Red | `#F85149` | Sai lầm, cảnh báo, rủi ro, cách làm cũ |

---

## 3. Bộ Font Chữ Tiêu Chuẩn (Typography)

1. **Font Tiêu Đề & Lời Thoại Chính:**
   - **`Montserrat`** (Trọng số: `800 ExtraBold` hoặc `900 Black`, IN HOA).
   - *Đặc điểm:* Hình học mạnh mẽ, nét dứt khoát, dễ đọc lướt trên điện thoại kể cả khi chạy nhanh.
2. **Font Điểm Rơi Cảm Xúc (Accent):**
   - **`Fraunces`** (Trọng số: `900 Black Italic` — đầy đủ dấu tiếng Việt).
   - *Đặc điểm:* Font Serif béo nghiêng hoài cổ, dùng cho các từ khóa "đắt" nhất câu.
3. **Font Thông Số & Dữ Liệu:**
   - **`Roboto Mono`** hoặc **`Space Mono`** (Đơn cách).
   - *Đặc điểm:* Dùng cho dòng mốc thời gian, bảng so sánh code, chỉ số kỹ thuật.

---

## 4. Cách Thể Hiện Chuyển Động (Motion Language)
- **Bố cục nửa trên - nửa dưới (Split Layout):** Nhân vật ngồi ở 1/3 dưới khung hình, 1/2 trên dành trọn cho các thẻ đồ họa Glassmorphism bay ra.
- **Punch-in Zoom:** Khi nói đến con số hoặc câu chốt, khung hình tự động phóng to `1.08x` đến `1.15x`.
- **Thanh tiến trình (Progress Pill):** Thẻ nhỏ `▸ Bước 1/3` lơ lửng góc trên màn hình.
- **Phụ đề Chunk Box:** Hiện từng cụm 1–3 từ, chữ to `62px`, đóng hộp tối mảnh, đổi màu tức thì theo ngữ cảnh.

---

## 5. Xem Trực Tiếp 300 Mẫu Đồ Họa Của Phong Cách Này
Mở file sau bằng trình duyệt để xem toàn bộ 300 thẻ đồ họa động:
👉 **[`style-library/02-kallaway/_preview/contact-sheet.html`](../../../style-library/02-kallaway/_preview/contact-sheet.html)**

---

## 6. Thông Số Cho lam-video

| Mục | Thông số |
|---|---|
| Khung | Dọc 9:16; nền tối `#0B0F19` khi dùng tách nền, hoặc giữ phòng thật + thẻ kính |
| Phụ đề | Cụm 1–3 từ, `Montserrat` 800–900 IN HOA khoảng 62 px, hộp tối mảnh; từ khoá cảm xúc `Fraunces` 900 Italic (không dùng `Abril Fatface` cho tiếng Việt) |
| Màu theo ngữ cảnh câu | Trắng `#FFFFFF` (55–75% lời dẫn) · Cam `#F09025` (con số, thống kê, CTA) · Đỏ `#F85149` (sai lầm, rủi ro, cách cũ) · Cyan `#37BDF8` (tên công cụ, khái niệm AI) · Xanh lá `#3FB950` (giải pháp đúng, kết quả) |
| Zoom và nhịp | Zoom mở đầu 1.16x→1.0x kèm tiêu đề Hook 3 s; punch-in 1.08–1.15x ở câu có số, từ khoá, kết quả, CTA; đẩy chậm 1.0x→1.08x ở câu dài hơn 2,5 s; không để khung đứng yên |
| Thanh tiến trình | Có: `▸ Bước 1/3 → 2/3 → Kết quả 3/3` (dùng `--steps` khi xuất CapCut) |
| Âm thanh | SFX cơ bản `models/sfx/` (click, pop, boom); không spam whoosh; nhạc nền tối giản −30 đến −35 dB dưới giọng −14 LUFS |
| Card | `style-library/02-kallaway` |
| Cách xuất hợp | A (CapCut) cho bản nhanh; B (HyperFrames) khi cần thẻ kính và tách nền |
