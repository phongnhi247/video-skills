# Hướng Dẫn Cảnh Trám AI, Thiết Kế Typography & Sound Design
## (Đúc Kết Từ Video "Thực Hành Tạo Cảnh Trám Với AI Trên CapCut")

Tài liệu này giải thích chính xác cách anh Nguyễn Đức Việt ứng dụng AI vào video thực tế:
> **"AI không dùng để làm trò lố mở màn giả trân. AI là công cụ sinh 'Cảnh trám' (Insert/B-roll Patch) cho những hành động khó quay thực tế, được kết nối với video tự quay bằng kỹ thuật Match Cut và hệ thống Sound Design chuyên nghiệp."**

---

## 1. Kỹ Thuật "Cảnh Trám AI" (AI B-Roll Patching) Chuẩn CapCut

Trong video hướng dẫn dự án `AI - nhay tu toa nha` của anh Nguyễn Đức Việt trên CapCut PC:
- **Bài toán:** Nhân vật muốn có một cảnh nhảy từ gờ tường cao ốc xuống đất để ẩn dụ cho hành động "bứt phá / nhảy vọt vào thực tế", nhưng không thể tự quay cảnh nhảy ngoài đời vì nguy hiểm.
- **Giải pháp 3 bước của anh Việt:**
  1. **Bước 1 (Quay clip thật - Live Footage):**
     - Quay cảnh bạn ngoài đời thực: Đứng trên một bậc thềm/bục thấp, nhảy xuống sàn và ngẩng mặt lên bắt đầu nói câu mở màn.
     - Trích xuất frame đầu tiên khi bạn đang bắt đầu bật nhảy làm ảnh mốc.
  2. **Bước 2 (Sinh clip AI phụ họa - AI Patch Footage):**
     - Đưa ảnh mốc vào AI Video Generator (Kling, Runway, Luma, Minimax) để AI tạo chuyển động nhân vật nhảy từ gờ tường cao ốc nhìn xuống toàn cảnh đường phố Hà Nội tấp nập xe cộ.
     - Thời lượng clip AI chỉ cần 2.5 - 3 giây.
  3. **Bước 3 (Ghép Match Cut trên Timeline CapCut):**
     - Đặt clip AI ở Track Video chính.
     - Ngay tại khoảnh khắc nhân vật trong clip AI tiếp đất: Cắt sang Clip thật đúng tại frame chân bạn chạm sàn và ngẩng mặt lên nói.

---

## 2. Hệ Thống Sound Design Bắt Buộc Cho Cảnh Trám AI

Một cảnh trám AI nếu không có âm thanh đồng bộ sẽ trông cực kỳ rời rạc và "giả". Bắt buộc phải sắp xếp 4 lớp âm thanh (Audio Layers) trên timeline CapCut:

```text
Track Video:   [ Clip Cảnh Trám AI: Nhảy Cao Ốc ] | [ Clip Thật: Tiếp Đất & Bắt Đầu Nói ]
                                                  ▲
                                             Điểm Match Cut
Track Audio 1: [-------- Suction Riser.wav --------]
Track Audio 2:             [-- Riser Layered.wav --]
Track Audio 3:                 [ Flyby Whoosh.wav ]
Track Audio 4:                                    [ IMPACT.wav ]
```

### Chi tiết các file âm thanh (Khớp với kho `models/sfx/qua-hd/`):
1. **`Suction Riser.wav` / `light-game-reverse-flyby-SBA-300420675.mp3` (`QUẠ BASIC/`):** Âm thanh hút ngược không khí (reverse suction/flyby), tạo cảm giác hồi hộp, dồn nén từ giây đầu tiên của clip AI.
2. **`Riser Layered.wav` / `cinematic-suspense-riser.mp3` (`SUSPEND ALERT/`):** Âm thanh tăng cao trào (crescendo) đè lên tầng suction để đẩy năng lượng đến đỉnh điểm.
3. **`Flyby Whoosh.wav` / `ES_Motion, Graphic, Slide, Whoosh - Epidemic Sound.wav` (`QUẠ BASIC/`):** Tiếng gió lướt mượt mà khi camera hoặc nhân vật lao vút qua không gian.
4. **`IMPACT.wav` / `ES_Impact, Dark, Cinematic, Snappy Hit - Epidemic Sound.wav` hoặc `cinematic-whoosh-to-sub-drop-6-SBA-300426173.mp3` (`QUẠ BASIC/`):** Tiếng nổ/va đập trầm ấm, chắc nịch (`Sub-bass Impact`) đặt **chính xác tại frame đầu tiên của clip người thật chạm đất**.
5. **`High-Pitch Hook Accent` (`anvil-high-pitched-ting-SBA-300283977.mp3` hoặc `Check 2.wav` trong `QUẠ BASIC/`):** Đặt ngay khoảnh khắc bật Title Card mở màn trong 3 giây đầu để kích hoạt phản xạ "ngoái đầu nhìn lại" theo chuẩn Quạ HD (tuân thủ quy tắc tối đa 1 High-Pitch / 7 giây).
---

## 3. Bộ Quy Chuẩn Typography Signature

### A. Title Card Mở Đầu (The Signature Contrast Pair)
Luôn luôn là sự kết hợp tương phản giữa 2 phong cách font:
- **Tầng 1 (Bold Sans-Serif ALL-CAPS):**
  - Font: `Montserrat ExtraBold` / `Inter Black` / `Plus Jakarta Sans ExtraBold`.
  - Quy cách: Viết HOA toàn bộ, màu trắng (`#FFFFFF`), tracking hẹp (`-0.02em`), shadow nhẹ (`0 4px 12px rgba(0,0,0,0.5)`).
  - Mục đích: Khẳng định chắc nịch, bóc trần vấn đề.
- **Tầng 2 (Serif Italic Editorial):**
  - Font: `Fraunces 700/900 Italic` / `Playfair Display Italic` / `Cormorant Garamond Italic`.
  - Quy cách: Chữ thường nghiêng, màu trắng kem (`#F4F0E8`) hoặc đỏ đậm (`#E11D48`), kích thước bằng 70-80% tầng 1.
  - Mục đích: Mang lại chiều sâu tri thức, thanh lịch như bìa tạp chí danh tiếng.

### B. Màn Hình Ngắt Ý Toàn Phần (Full-Screen Typographic Break)
Khi chuyển từ phần nêu vấn đề sang phần bài học giải pháp:
- Toàn bộ video chuyển sang nền đen tuyền (`#000000`) trong khoảng `1.2s - 1.8s`.
- Ở giữa màn hình:
  - Dòng trên: Sans Bold Hoa (`BƯỚC VÀO CĂN PHÒNG LẠ`)
  - Dòng dưới: Serif Italic (`Việc đầu tiên bạn làm ?`)
- Ở chân màn hình (Footer) chia 3 phần nhỏ tinh tế (Font Mono hoặc Sans nhỏ 11px):
  - Bên trái: `Viral Video COURSE`
  - Ở giữa: `Hotline / Zalo: 0934.68.86.32`
  - Bên phải: `Năm 2026`

### C. Phụ Đề Chạy Thoại (Subtitle Minimalist)
- Không dùng font hoạt hình viền đen viền vàng lòe loẹt.
- Đặt font `Serif Italic` hoặc `Plus Jakarta Sans Regular` màu trắng/xám mờ (`#E2E8F0`).
- Căn giữa ngay dưới ngực áo của người nói.
- Nhịp xuất hiện: Từng cụm 3 - 5 từ theo nhịp thở của câu nói.

---

## 4. Prompt Mẫu Cho Cảnh Trám AI (Image-to-Video)

Khi cần tạo cảnh trám cho các hành động ẩn dụ, sử dụng cú pháp prompt chuẩn:

### Mẫu 1: Nhảy Bứt Phá Từ Cao Ốc Xuống Bối Cảnh Thực
```text
Cinematic vertical 9:16 shot, a professional man standing on the concrete ledge of a high-rise building overlooking busy Hanoi street traffic at dusk, suddenly leaping forward into dynamic freefall, realistic motion blur, camera tracking rapidly downward, landing precisely to match the exact pose and frame of the end-image, 4k photorealistic, cinematic lighting.
```

### Mẫu 2: Di Chuyển Xuyên Không Gian Bằng Cử Chỉ Tay (Whip Portal)
```text
Dynamic handheld shot, motion blur transition, a person's hand sweeping rapidly across the lens, seamlessly cutting from an outdoor green park into a cozy minimalist studio with monstera plants, matching lighting and color balance, clean cinematic finish.
```

### Mẫu 3: Bàn Tay Thao Tác Với Không Gian Ảo
```text
Extreme close-up macro shot, hands typing with precision on a sleek laptop keyboard in a warm wooden room, the screen subtly glowing with code and typography, soft cinematic depth of field, warm ambient lighting, 4k.
```
