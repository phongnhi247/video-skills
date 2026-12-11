# Sổ Tay Sound Design & Thư Viện Âm Thanh Thực Chiến (Quạ HD & Nguyễn Đức Việt Style)
## ("Vừa Đúng Kỹ Thuật, Vừa Có Gu" — Tâm Lý Học Thính Giác & Bản Đồ 500+ SFX)

Tài liệu này chuẩn hóa tư duy và kỹ thuật chèn Sound Effects (SFX) được bóc tách từ video thực chiến của **Quạ HD** (*"Cách chèn Sound Effects để vừa đúng kỹ thuật, lại vừa có gu"*) kết hợp cùng hệ thống nhịp điệu thị giác của **Nguyễn Đức Việt** và kho tài nguyên **`models/sfx/qua-hd/`** (tải trực tiếp từ bộ **BASIC SFX QUẠ HD**).

> **Triết lý cốt lõi:**
> *"Mở đầu video mà không có Sound Effect thì nghe kỳ kỳ, thiếu thiếu. Ai cũng biết chỗ tìm file SFX, nhưng ăn nhau ở cách dùng sao cho vừa đúng kỹ thuật, vừa có 'gu'. Sound Effect sinh ra là để 'đánh lừa' não bộ: không cần giả lập giống hệt âm thanh ngoài đời thực 100%, chỉ cần khớp đúng nhịp hình ảnh và nghe bắt tai, hợp lý là thắng!"*

---

## 1. 4 Nguyên Tắc Vàng Khi Chèn Sound Effects (Psychoacoustic Rules)

### Nguyên tắc 1: "Tần Số Cao Gây Ngoái Đầu" Ở 3–5 Giây Mở Đầu (High-Pitch Hook)
- **Cơ chế tâm lý học thần kinh:** Sóng âm dao động nhanh tạo ra **tần số cao (High-Frequency / High-Pitch)**. Não bộ con người có phản xạ định hướng tự nhiên (Orienting Reflex) cực nhạy với những âm thanh sắc, đanh, hơi chói nhẹ (*"đinh đinh, keng keng, rắc rắc, tách tách"* giống âm thanh kích thích sự chú ý trong phim điện ảnh/kinh dị).
- **Ứng dụng:** Đặt các SFX tần số cao ngay ở **3–5 giây mở đầu (Intro/Hook)** khi bật tiêu đề, bật câu hỏi hoặc chuyển cảnh nhanh để ép khán giả đang lướt vô thức phải **"ngoái đầu nhìn lại"** màn hình.

### Nguyên tắc 2: Quy Tắc 7 Giây & Xen Kẽ Tinh Tế (The 7-Second Anti-Fatigue Rule)
- **Cấm kỵ (Đừng Lạm Dụng):** Tuyệt đối KHÔNG spam âm thanh tần số cao hoặc tiếng gió xé (`whoosh`) liên tục ở mọi câu nói. Spam SFX cao tần sẽ gây mỏi thính giác (ear fatigue) và làm người xem "nhức đầu, mệt não" rồi thoát video.
- **Định lượng chuẩn:**
  - Trung bình **cứ mỗi 7 giây mới có tối đa 1 SFX High-Pitch căng thẳng/sắc bén**.
  - **Xen kẽ (Alternation):** Giữa các điểm nhấn High-Pitch phải đan xen các âm thanh trầm/ấm/mềm (`Pop`, `Soft Click`, `Sub-Drop`, `Tap`) hoặc khoảng nghỉ tự nhiên của giọng nói.

### Nguyên tắc 3: "Đánh Lừa Cảm Giác" Thay Vì Tả Thực Cứng Nhắc (Sweetening > Literal Foley)
- Khi một thẻ chữ, hình ảnh hay cử chỉ tay xuất hiện, bạn không cần tìm đúng tiếng vật lý ngoài đời của vật thể đó.
- Hãy chọn âm thanh **đồng điệu với năng lượng của chuyển động**:
  - Thẻ chữ bật ra dứt khoát $\rightarrow$ Tiếng `Check 2.wav` hoặc `anvil-high-pitched-ting`.
  - Cụm đồ họa trượt đa tầng $\rightarrow$ Tiếng `fast-hi-tech-transformation` hoặc `Magic click sfx`.
  - Nhấn mạnh ý nghiêm trọng $\rightarrow$ Tiếng `ES_Impact, Dark, Cinematic, Snappy Hit`.

### Nguyên tắc 4: Khớp Đỉnh Sóng Âm Với Điểm Rơi Thị Giác (Transient-to-Frame Sync)
- Nhiều file SFX có một đoạn dạo đầu (pre-roll / whoosh buildup) trước khi vào đỉnh nổ (transient peak).
- **Quy tắc đặt trên Timeline:** Đặt **đỉnh cao nhất của sóng âm (Waveform Peak)** trùng khớp chính xác (sai số $\le 2$ frames) với frame mà chữ/ảnh chạm điểm dừng hoặc cảnh mới vừa cắt sang.

---

## 2. 6 SFX Mẫu Kinh Điển Trong Video Quạ HD (Đã Có Sẵn Trong Repo)

Đây là 6 file SFX tiêu biểu được minh họa trực tiếp bằng Waveform trong video hướng dẫn của Quạ HD, nằm trong thư mục `herk-edit-kit/models/sfx/qua-hd/QUẠ BASIC/`:

| STT | Tên Hiển Thị Trong Video | File Thực Tế Trong `models/sfx/qua-hd/QUẠ BASIC/` | Đặc Điểm Sóng Âm (Waveform) | Thời Điểm Sử Dụng Tối Ưu |
|---|---|---|---|---|
| **1** | `Anvil high pitched` | `anvil-high-pitched-ting-SBA-300283977.mp3` | Đỉnh transient nhọn sắc ngay đầu, ngân đuôi kim loại tần số cao dài | Mở màn Hook (0–3s), bật từ khóa cực kỳ quan trọng hoặc số liệu đắt giá |
| **2** | `Check 2` | `Check 2.wav` | Gai sóng đầu gọn, sắc, tắt nhanh sạch sẽ | Khi đánh dấu tích `[✔]`, xác nhận luận điểm đúng, hoặc bật thẻ chữ ngắn |
| **3** | `Check 4` | `Check 4.mp3` | Đỉnh sóng đanh, dày hơn Check 2 một chút | Đếm bước `1/3 -> 2/3 -> 3/3`, bật từng dòng trong danh sách liệt kê |
| **4** | `Magic click sfx` | `Magic click sfx.mp3` | Cụm sóng đầu dày kèm hạt âm lấp lánh (sparkle tail) | Bật ảnh minh họa, khoanh vùng chi tiết, hoặc biến đổi Trước $\rightarrow$ Sau |
| **5** | `Motion Graphic Whoosh` | `ES_Motion, Graphic, Slide, Whoosh - Epidemic Sound.wav` | **2 đỉnh sóng kép** cách nhau một nhịp ngắn | Khi thẻ đồ họa (Motion Graphic Card) trượt vào rồi trượt ra / đổi trạng thái |
| **6** | `Fast hi tech transformation` | `fast-hi-tech-transformation-SBA-300462122.mp3` | Chuỗi gai sóng răng cưa tăng dần biên độ và kết bằng 1 đỉnh sắc | Khi lắp ghép nhiều thành phần UI, chạy chữ tốc độ cao, hoặc mở hộp tài nguyên |

---

## 3. Bản Đồ Phân Loại Kho SFX Local (`herk-edit-kit/models/sfx/qua-hd/`)

Toàn bộ bộ sưu tập **BASIC SFX QUẠ HD** đã được tải và lập chỉ mục tại `herk-edit-kit/models/sfx/qua-hd/` (kèm `manifest.json` chứa 2.376 mục và 497 file âm thanh core lưu sẵn offline):

### A. Nhóm 1: `QUẠ BASIC` (112 files — Bộ chủ lực dựng Reels/TikTok/Shorts)
- **High-Pitch Hook & Ding (Gây chú ý 3s đầu):**
  - `anvil-high-pitched-ting-SBA-300283977.mp3` (Tiếng đe kim loại ngân cao kinh điển)
  - `shine ding.mp3`, `chime-shimmer-SBA-300148303.mp3`, `fairy-glitter-shine-4-SBA-300419814.mp3`
  - `Twinkle - Sound Effect - Sound Central.mp3`, `SM64 Star Sparkle Sound - Sicarius.mp3`
  - `ES_Spell, Cast, Heal, Holy, Cleanse, Positive, Twinkle, Glimmer 09 - Epidemic Sound.wav`
- **UI Click, Check & Keyboard (Nhịp chữ, Checklist, Thao tác):**
  - `Check 2.wav`, `Check 3.mp3`, `Check 4.mp3`, `Check 5.mp3`
  - `Magic click sfx.mp3`, `Button Click2.wav`, `Click_07.wav`, `Click_09.wav`, `click-match-SBA-300139673.mp3`
  - `Keyboard_04.wav`, `Mechanical Keyboard Click 03.wav`, `Finger snap sound effect.mp3`
- **Pop & Cute Reveal (Bật ảnh mẫu, Sticker, Callout nhẹ nhàng):**
  - `cartoon-pop-up-SBA-300462910.mp3`, `pop-plop-alert-2-user-interface-notification-SBA-300463304.mp3`
  - `Comical Pop Sound (Anime Sound) - Sound Effect for editing - Sound Library.mp3`
  - `Cute Appearance Sound Effect.mp3`, `Jiggle Wiggle Sound Effect.mp3`
- **Transition, Whoosh & Tech Transformation (Chuyển cảnh & Đồ họa):**
  - `ES_Motion, Graphic, Slide, Whoosh - Epidemic Sound.wav`
  - `ES_Swipe 08 - Epidemic Sound.wav`, `ES_Whoosh 02 - Epidemic Sound.wav`
  - `fast-hi-tech-transformation-SBA-300462122.mp3`, `fast-rise-SBA-300287059.mp3`
  - `reveal-transition-sound-effect-SBA-300421284.mp3`, `cinematic whoosh reveal 4.mp3`
  - `Beep Transition.wav`, `Glitch - 1.wav`, `Glitch - 2.wav`, `Glitch - 7.wav`, `tape machine fast rewind.mp3`
- **Impact, Drop & Tension (Điểm rơi nghịch lý, Cảnh báo, Chốt ý):**
  - `Approach & Bass Drop 02.wav`, `cinematic-whoosh-to-sub-drop-6-SBA-300426173.mp3`
  - `ES_Impact, Dark, Cinematic, Snappy Hit - Epidemic Sound.wav`
  - `cinematic-drum-hit-tom-SBA-300063140.mp3`, `iron-hit-impact-drum-kick-3-SBA-300420609.mp3`
  - `glitch-morphing-epic-impact-3-SBA-300420204.mp3`, `Cinematic Tension Buildup Sound Effect.mp3`

### B. Nhóm 2: `SFX NHẬT BẢN` (11 files — Chuyên trị Title Card, Tin Tức & Quyết Định)
Thư mục `models/sfx/qua-hd/SFX NHẬT BẢN/` mang âm hưởng TV Show / Editorial Nhật Bản cực kỳ sắc gọn:
- `タイトル表示.mp3` (*Title Display* — Tiếng bật tiêu đề lớn mở màn)
- `ニュースタイトル表示1.mp3`, `ニュースタイトル表示2.mp3`, `ニュースタイトル表示3.mp3` (*News Title Display 1–3* — Tiếng bật tít báo chí / luận điểm chính)
- `プレゼンタイトル表示2.mp3` (*Presentation Title Display* — Tiếng chuyển slide kiến thức)
- `カーソル移動10.mp3` (*Cursor Move* — Tiếng di chuyển con trỏ chọn mục)
- `決定ボタンを押す3.mp3`, `6.mp3`, `33.mp3`, `41.mp3`, `46.mp3` (*Decision Button Press* — Tiếng bấm nút chốt quyết định / xác nhận)

### C. Nhóm 3: `SUSPEND ALERT` (67 files — Kịch tính, Cảnh báo lỗi sai, Bắt bài tâm lý)
Thư mục `models/sfx/qua-hd/SUSPEND ALERT/` dùng khi bóc trần sai lầm ("Đừng lạm dụng", "Lỗi chí mạng"):
- **Riser & Suspense:** `cinematic-suspense-riser.mp3`, `incoming_suspense-maximilien_-1060577487.mp3`, `suspense-hi-tech.mp3`, `SUDDEN SUSPENSE.mp3`, `SUSPENSE #1..#4.mp3`.
- **Impact & Bass:** `HitBoomImpactThud (Movie Trailer Cinematic) - Sound Effect.mp3`, `Bass Drop - Sound Effect (HD) ( 160kbps ).mp3`, `711816__leonseptavaux__drums_kit_gong_2.wav`, `clang.wav`.
- **Alert & Error:** `MGS ALERT.mp3`, `erro.mp3`, `windows-error-online-audio-converter.mp3`, `Heartbeat progressive, slow to fast.mp3`.

### D. Nhóm 4: `Anime SFX` (52 files — Biểu cảm hài hước, Chuyển trạng thái, Điểm nhấn vui)
Thư mục `models/sfx/qua-hd/Anime SFX/`:
- **Tích cực / Khám phá:** `Discovery.mp3`, `Done Bell.mp3`, `Cute Appearance 1.mp3`, `Epic Twinkle.mp3`, `Dream Bubble.mp3`, `Surprise Pop.mp3`.
- **Ngập ngừng / Quê độ (Khi minh họa lỗi "kỳ kỳ, thiếu thiếu"):** `Awkward Moment.mp3`, `Awkward Pause.mp3`, `Awkward Spring Pluck.mp3`, `Big Disappointment.mp3`, `Comical Question Mark.mp3`.
- **Nhấn mạnh / Chuyển cảnh:** `Critical Point.mp3`, `Cartoony Point.mp3`, `Bamboo Hit.mp3`, `Camera Whoosh 01.mp3`, `Camera Whoosh 02.mp3`.

### E. Nhóm 5: `Mister Horse Free SFX` (255 files offline + 2.132 files trong `manifest.json`)
Thư mục `models/sfx/qua-hd/Mister Horse Free SFX/` cung cấp bộ âm thanh thiết kế đồ họa (Motion Design) chuẩn phòng thu quốc tế, chia sẵn theo 14 thư mục con đã tải về máy:
- `Click/` (35 files), `Pop/` (43 files), `Tap _ Knock/` (19 files), `Blip/` (3 files), `Bleep/` (8 files)
- `Clink/` (19 files), `Clang/` (10 files), `Doink/` (11 files), `Zip/` (10 files)
- `Crumple/` (7 files — tiếng vò giấy cho Metaphor B-roll), `Rustle/` (27 files — tiếng sột soạt giấy/vải)
- `Puff/` (15 files), `Rewards/` (20 files — tiếng hoàn thành/chiến thắng), `Swoosh/` (33 files — tiếng lướt mượt nhẹ)

---

## 4. Kỹ Thuật Visual Kết Hợp Sound Design Học Từ Video Quạ HD

Ngoài âm thanh, video của Quạ HD còn sử dụng 3 thủ pháp thị giác cực kỳ đắt giá để tôn SFX lên:

1. **Thủ pháp "Contrast Desaturation Toggle" (Tắt/Bật Trạng Thái Giác Quan):**
   - Khi nói về hậu quả của việc thiếu yếu tố kỹ thuật (*"nghe nó kỳ kỳ, thiếu thiếu"*): Chuyển màu video sang **Trắng Đen (Desaturate 100%)**, ngắt nhạc nền và hiển thị nút gạt UI `SFX [OFF]` màu đỏ/xám.
   - Ngay khi nói *"chỉ cần vài cái sound effect nhỏ thôi là khác liền"*: Bật nút gạt `SFX [ON]` màu xanh lá (`#22C55E`) kèm tiếng `Check 2.wav` + trả lại màu sắc rực rỡ và nhạc nền.
2. **Thủ pháp "Dark Warped Checkerboard Showcase" (Sân Khấu Hóa Tài Nguyên Kỹ Thuật):**
   - Khi cần hiển thị file âm thanh, dạng sóng (Waveform) hoặc cấu trúc Timeline: Dùng nền lưới ô vuông đen-xám uốn cong 3D nhẹ (Warped Checkerboard) làm nổi bật khối Waveform màu xanh lam (`#3B5BDB`) có con trỏ playhead trắng chạy ngang qua đúng đỉnh sóng.
3. **Thủ pháp "3D Gradient Keyword Pop" & "Red Warning Shake":**
   - **Từ khóa công thức (`XEN KẼ`, `7 GIÂY CÓ 1 SFX HIGH PITCH`):** Chữ Sans ExtraBold nghiêng nhẹ đặt ngang ngực, phủ Gradient Xanh Dương (`#60A5FA` $\rightarrow$ `#2563EB`) kèm bóng đổ 3D tách khỏi áo đen.
   - **Từ khóa cấm kỵ (`ĐỪNG LẠM DỤNG`):** Đổi toàn bộ ánh sáng viền khung hình sang Vignette Đỏ cảnh báo, chữ màu Đỏ tươi (`#EF4444`) rung nhẹ (shake) kèm âm thanh cảnh báo trầm.

---

## 5. Bảng Thông Số Phối Trộn Thực Chiến Đã Được Duyệt (Verified Mix Recipe)

Công thức mức âm lượng (Gain dB) và căn đỉnh sóng (Transient Peak Sync) đã được kiểm chứng và duyệt thực tế trên một dự án thật:

- **Giọng nói chính (Voice):** Chuẩn `-14 LUFS` (nổi bật 100%).
- **Nhạc nền (Lofi Chill Bed):** `-35.0 dB` (lót nền cực êm, không bao giờ tranh chấp dải tần giọng nói).
- **Công thức căn đỉnh sóng (Peak Alignment Formula):**
  $$\text{start\_sec} = \max\big(0,\; \text{target\_event\_sec} - \min(\text{peak\_offset\_sec},\; 0.45)\big)$$
  *(Đảm bảo đỉnh năng lượng cao nhất của file SFX rơi đúng vào frame hình ảnh xuất hiện, đồng thời cắt đuôi mượt bằng Fade-out `80ms`).*
- **Bảng phân bổ mức âm lượng SFX chuẩn (Normalized Peak Target):**
  - **Hook High-Pitch (`anvil-high-pitched-ting`):** `-13.0 dB` kết hợp lót trầm `Approach & Bass Drop 02.wav` ở `-16.0 dB`.
  - **Tiêu đề Ngắt ý / Chuyển chương (`SFX NHẬT BẢN/ニュースタイトル表示1.mp3`):** `-12.0 dB` kết hợp `cinematic-whoosh-to-sub-drop-6` ở `-14.5 dB`.
  - **Bật 3 ảnh Pop-up theo tay chỉ (Xen kẽ 3 tiếng khác nhau):** `cartoon-pop-up` $\rightarrow$ `Anime SFX/Surprise Pop` $\rightarrow$ `pop-plop-alert-2` ở mức `-11.5 dB`.
  - **Điểm nhấn cảm xúc "Hơi phèn / Ngập ngừng" (`Anime SFX/Awkward Pause.mp3`):** `-15.0 dB`.
  - **Báo lỗi kết quả sai (`SUSPEND ALERT/erro.mp3`):** `-13.5 dB`.
  - **Thao tác bàn phím B-roll (`Mechanical Keyboard Click 03.wav`):** `-13.5 dB`.
  - **Minh họa đa phong cách (Mỗi gu thẩm mỹ 1 chất âm):**
    - Sang trọng / Editorial: `Magic click sfx.mp3` (`-11.5 dB`)
    - Màu nước / Mộng mơ: `fairy-glitter-shine-4.mp3` (`-14.0 dB`)
    - Hiện đại / Infographic: `fast-hi-tech-transformation.mp3` (`-12.5 dB`)
  - **So sánh Trước & Sau (`ES_Motion, Graphic, Slide, Whoosh.wav` + `Check 2.wav`):** `-13.0 dB` + chốt `-11.5 dB`.
  - **Chuỗi đếm danh sách 1 $\rightarrow$ 4 (`Check 2.wav` $\rightarrow$ `Check 3.mp3` $\rightarrow$ `Check 4.mp3` $\rightarrow$ `決定ボタンを押す3.mp3`):** `-11.5 dB`.
  - **Mở quà & CTA Comment (`Anime SFX/Dream Bubble.mp3` $\rightarrow$ `shine ding.mp3` + `chime-shimmer.mp3`):** `-14.5 dB` $\rightarrow$ `-11.5 dB` + `-13.5 dB`.

---

## 6. Kho 20 Bản Nhạc Nền Không Bản Quyền Lưu Sẵn Offline (`herk-edit-kit/models/bgm/`)

Toàn bộ 20 bản nhạc nền Instrumental kinh điển (đã chuẩn hóa `48kHz 192kbps Stereo MP3`, kèm chỉ mục `models/bgm/manifest.json`) được chia theo 4 Mood/Gu thẩm mỹ:

| Nhóm Mood | Đường dẫn trong `models/bgm/` | Thời lượng | Mức Gain khuyên dùng | Bối cảnh / Chủ đề video phù hợp nhất |
|---|---|---|---|---|
| **1. Lofi Chill**<br>*(Sổ tay, Hướng dẫn AI, Thiết kế)* | `01-lofi-chill/01_lukrembo_biscuit.mp3` | `132.0s` | `-35 dB` | Lofi ấm áp quốc dân, hợp hướng dẫn ChatGPT / Thiết kế / Sổ tay |
| | `01-lofi-chill/02_lukrembo_bread.mp3` | `160.0s` | `-35 dB` | Giai điệu Rhodes piano êm dịu cho video chia sẻ mẹo thực chiến |
| | `01-lofi-chill/03_lukrembo_marshmallow.mp3` | `180.0s` | `-35 dB` | Lofi tươi sáng, thân thiện, hợp giải thích từng bước (Step-by-step) |
| | `01-lofi-chill/04_lukrembo_rose.mp3` | `163.2s` | `-35 dB` | Lofi sâu lắng, tinh tế, hợp phân tích tư duy & thẩm mỹ |
| | `01-lofi-chill/05_lakey_inspired_chill_day.mp3` | `180.0s` | `-35 dB` | Chillhop kinh điển, tạo dòng chảy mượt mà cho Talking-head |
| **2. Curious Explainer**<br>*(Quạ HD, Vox, Huy Đào)* | `02-curious-explainer/06_kevin_macleod_sneaky_snitch.mp3` | `136.6s` | `-32 dB` | Pizzicato kích thích sự tò mò, bắt bài tâm lý, bóc lỗi sai |
| | `02-curious-explainer/07_kevin_macleod_scheming_weasel.mp3` | `89.2s` | `-32 dB` | Nhịp nhanh hóm hỉnh khi minh họa thao tác sai / lúng túng |
| | `02-curious-explainer/08_kevin_macleod_investigations.mp3` | `93.6s` | `-32 dB` | Nhạc điều tra / giải phẫu kỹ thuật kiểu Quạ HD & Vox |
| | `02-curious-explainer/09_lukrembo_onion.mp3` | `136.0s` | `-34 dB` | Groovy Lofi nảy nhịp, giữ sự chú ý cao cho bóc tách kỹ thuật |
| | `02-curious-explainer/10_jazz_comedy_bossa_antigua.mp3` | `180.0s` | `-33 dB` | Bossa Nova / Jazz nhẹ nhàng, thông minh, rất có gu |
| **3. Warm Acoustic**<br>*(Nguyễn Đức Việt, Tâm sự nghề)* | `03-warm-acoustic/11_lukrembo_butter.mp3` | `154.7s` | `-35 dB` | Giai điệu ấm áp, gần gũi như ngồi trò chuyện phòng trà |
| | `03-warm-acoustic/12_lukrembo_chocolate.mp3` | `131.2s` | `-35 dB` | Nhạc nền mộc mạc, truyền cảm hứng, kể chuyện cá nhân |
| | `03-warm-acoustic/13_acoustic_breeze_bensound.mp3` | `157.2s` | `-35 dB` | Guitar thùng trong trẻo, tạo sự tin cậy và chân thành |
| | `03-warm-acoustic/14_warm_piano_autumn_leaves.mp3` | `112.3s` | `-35 dB` | Piano & Lofi ấm cúng, hợp đúc kết bài học 15 năm nghề |
| | `03-warm-acoustic/15_ghostrifter_morning_routine.mp3` | `120.2s` | `-35 dB` | Nhịp thở thư thái, tích cực, nâng đỡ giọng nói trầm ấm |
| **4. Minimal Tech**<br>*(AI, Công nghệ, Editorial)* | `04-minimal-tech/16_lakey_inspired_blue_boi.mp3` | `105.5s` | `-35 dB` | Beat hiện đại, gọn gàng, hợp chủ đề AI, ChatGPT, Automation |
| | `04-minimal-tech/17_lakey_inspired_better_days.mp3` | `180.0s` | `-35 dB` | Atmospheric chillhop sang trọng, hợp công nghệ & hiệu suất |
| | `04-minimal-tech/18_ghostrifter_subtle_break.mp3` | `142.1s` | `-35 dB` | Minimal beat tinh tế, không lấn giọng nói, giữ nhịp hiện đại |
| | `04-minimal-tech/19_ambient_tech_pulse_scholes.mp3` | `180.0s` | `-35 dB` | Groove bassline mượt, hiện đại cho hướng dẫn phần mềm/tool |
| | `04-minimal-tech/20_modern_editorial_fashion_lofi.mp3` | `117.2s` | `-35 dB` | Tone Editorial sang trọng, hợp thiết kế, Quiet Luxury, Branding |
