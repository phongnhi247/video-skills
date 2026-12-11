# 03 · Natural Clean Ver 2 (Chân Thật & Gần Gũi)

> **"Bảo toàn 100% không gian phòng quay thực tế, loại bỏ sự giả tạo của tách nền AI, tăng tối đa sự tin cậy và ấm áp."**

![Demo Natural Clean](demo-natural-ver2.png)

---

## 1. Cảm Hứng & Định Vị Phong Cách
- **Cảm hứng:** Dành cho những diễn giả và chuyên gia muốn giữ không gian phòng làm việc, kệ sách hoặc studio thực tế của mình mà không muốn bị tách nền hay làm mờ nhân tạo.
- **Cảm xúc mang lại:** Chân thật, gần gũi, đời thường nhưng vẫn cực kỳ chuyên nghiệp và chỉn chu.
- **Phù hợp nhất cho:**
  - Video tư vấn, tâm sự, chia sẻ kinh nghiệm thực chiến (Coaching, Mentoring).
  - Video podcast, phỏng vấn, vlog giáo dục đời sống.
  - Những ai đã có góc quay decor đẹp, ánh sáng tốt.

---

## 2. Điểm Khác Biệt Cốt Lõi (So với Phong cách Tách Nền)

| Yếu tố | Phong cách Tách Nền AI thông thường | Phong cách Natural Clean Ver 2 |
|---|---|---|
| **Bối cảnh phía sau** | Bị xóa thay bằng nền phẳng hoặc video stock | **Giữ trọn 100% bối cảnh quay thực tế sắc nét** |
| **Đường viền tóc/quần áo** | Dễ bị lem nhem hoặc nhấp nháy hạt (noise) | **Tuyệt đối sắc nét, không viền giả** |
| **Vị trí đồ họa** | Nằm sau lưng người nói | **Thẻ kính mờ lơ lửng tinh tế ở nửa trên hoặc cạnh bên** |
| **Cảm giác người xem** | Giống như đang xem video quảng cáo/AI | **Giống như đang trò chuyện trực tiếp 1-1** |

---

## 3. Cách Thể Hiện Đồ Họa & Chuyển Động
1. **Dynamic Cards Overlay (Đồ họa kính nổi):**
   - Các thẻ card minh họa (`Glassmorphism` với độ mờ nền `backdrop-filter: blur(12px)`) chỉ xuất hiện đúng vào giây nhắc tới từ khóa ở nửa trên màn hình.
   - Thẻ tự động trượt ra (`Slide-in`) kèm hiệu ứng mờ dần (`Fade-out`) nhịp nhàng sau 3–5 giây.
2. **Punch-in Jump Cuts (1.08x):**
   - Phóng cận toàn khung hình `1.08x` ở những câu đắt giá hoặc khi đưa ra ví dụ cụ thể để tạo nhịp thở thị giác.
3. **Phụ Đề Động Nổi Bật (Dynamic Keyword ASS):**
   - Phụ đề đặt ở vùng ngực áo, chữ trắng có viền bóng đổ (`Drop-shadow`).
   - Tự động quét từ khóa và tô màu vàng chanh (`#FDE047`) hoặc đỏ cam (`#FB7185`) ngay lúc đọc tới.

---

## 4. Script Mã Nguồn Tham Khảo
Quy trình render của phong cách này được lưu sẵn tại:
👉 `herk-edit-kit/scripts/render_ver2_final.py` (chỉ có trên máy gốc, không nằm trong bộ lõi công khai)

---

## 5. Thông Số Cho lam-video

| Mục | Thông số |
|---|---|
| Khung | Video người nói full màn hình, giữ nguyên phòng thật; không tách nền, không khung, không chia đôi màn hình |
| Phụ đề | Ngang ngực, chữ trắng có bóng đổ; từ khoá vàng chanh `#FDE047` hoặc đỏ cam `#FB7185` sáng lên đúng lúc đọc |
| Đồ hoạ | Ảnh/thẻ chỉ bật lên đúng giây nhắc từ khoá ở nửa trên hoặc cạnh bên, trượt vào rồi mờ đi sau 3–5 s; thẻ kính mờ `blur(12px)` là tuỳ chọn (hồ sơ kênh có thể cấm) |
| Zoom và nhịp | Punch-in 1.08x ở câu đắt giá hoặc ví dụ cụ thể; không punch-in khi ảnh đang che vùng gần mặt |
| Thanh tiến trình | Không bắt buộc |
| Âm thanh | Pop rõ khi ảnh bật lên, click nhẹ; nhạc nền −30 đến −35 dB |
| Card | Không cần card; dùng ảnh chụp màn hình, bình luận, bằng chứng của chính video |
| Cách xuất hợp | A (CapCut) |
