---
name: lam-video
description: Quy trình dựng video talking-head tiếng Việt từ thư mục input tới CapCut hoặc MP4 — phân tích video mẫu bằng rea-video (nếu có), cắt lặp/vấp/khoảng lặng có bảng duyệt trước khi cắt (detect-retakes + detect_stumbles), transcript faster-whisper căn thời gian bằng whisperX offline, quét mặt tính vùng phụ đề, phân tích bản cắt thô và đề xuất 2–3 phương án theo gói phong cách + hồ sơ kênh, beat sheet, xuất CapCut (zoom/keyframe, phụ đề màu, SFX) hoặc HyperFrames MP4, ghi bài học vào KAIZEN. Màu, font, nhịp hình nằm trong gói phong cách, không nằm trong skill này.
---

# Skill `lam-video` — Quy trình dựng video talking-head

Skill này chỉ chứa **quy trình**. Vẻ ngoài của video (màu, font, phụ đề, zoom, SFX) lấy từ **gói phong cách** người dùng chọn ở Chốt Duyệt 1; luật riêng của từng kênh lấy từ **hồ sơ kênh**.

## Thư mục và lệnh

- Chạy mọi lệnh ở thư mục gốc bộ lõi (thư mục chứa `scripts/` và `.venv/`). Python luôn gọi `.venv/Scripts/python.exe`.
- Nguyên liệu: `../input/<ten-video>/`. Thành phẩm: `../output/<ten-video>/`. Dự án dựng: `video-projects/<ten-video>/`.
- Hồ sơ kênh: `../kenh/<ten-kenh>.md` (kênh nào mặc định phong cách nào, luật riêng của kênh). Luật chung của người dùng (nếu có): `../kaizen/USER_PREFERENCES.md`. Chưa có hồ sơ kênh thì hỏi người dùng, không đoán.
- Gói phong cách: `docs/phong-cach-video/<so-ten>/README.md`, mỗi gói có mục **"Thông số cho lam-video"**. Card động: `style-library/registry.json`.
- Ưu tiên công cụ chạy trên máy (miễn phí, offline). Chỉ gọi dịch vụ trả phí hoặc gửi dữ liệu ra ngoài khi người dùng đồng ý.

## Quy trình

### Bước 0 (khi có video mẫu): Phân tích video tham khảo bằng rea-video
Chạy khi người dùng đưa link hoặc file video mẫu và muốn "làm giống", "học theo", "phân tích", "so sánh". Không có thì bỏ qua.

1. Đọc `.claude/skills/rea-video/SKILL.md` và làm theo. Chưa cài thì xem `docs/cai-rea-video.md`.
2. Link thì tải bằng `yt-dlp -o "../input/<ten-video>/reference/%(id)s.%(ext)s" "<link>"`; file thì chép vào `../input/<ten-video>/reference/`. Video mẫu chỉ để phân tích, không ghép cảnh của người khác vào video của mình.
3. Chạy `rea-video survey <file> -o ../output/rea/<ten-video>/` rồi `rea-video summary .../breakdown.json`. Báo cáo dịch sang tiếng Việt `report_vi.md`. Chữ và lời thoại tiếng Việt lấy từ `.srt` hoặc tự đọc khung hình, vì OCR/ASR của rea-video không đọc được tiếng Việt có dấu. Không bật `--vlm`, không chạy `remake-run` khi chưa được đồng ý.
4. Ghi bảng **"Học từ video mẫu"** vào `video-projects/<ten-video>/DESIGN.md`: nhịp cắt (số cảnh/phút, độ dài cảnh), cách mở 3 giây đầu, kiểu phụ đề, loại cảnh, SFX khớp khoảnh khắc nào, nhạc nền, màu và ánh sáng. Mỗi điểm ghi **làm theo / điều chỉnh / không theo** và lý do (giữ luật của kênh).

### Bước 1: Quét nguyên liệu, kiểm tra file gốc, tạo dự án
1. Mỗi video một thư mục `../input/<ten-video>/`. File bỏ thẳng vào `../input/` thì đặt tên theo chủ đề rồi dọn vào thư mục con. Video người nói chính là `raw.mp4` hoặc file `.mp4`/`.mov` lớn nhất; liệt kê ảnh và clip B-roll đi kèm, cùng kịch bản (`.md`, `.txt`, `.docx`) nếu có.
2. **Kiểm tra chất lượng file gốc trước khi làm gì khác:**
   ```bash
   ffprobe -v error -select_streams v:0 -show_entries stream=width,height,bit_rate,color_transfer -of csv=p=0 "<file>"
   ```
   Cạnh ngắn dưới 1080 thì dừng, báo người dùng: file có thể đã bị nén khi gửi qua Telegram/Zalo, nhờ gửi lại dạng "tệp/file" (hoặc Drive, cáp). `color_transfer` là `arib-std-b67` (HLG) hoặc `smpte2084` (PQ) thì là video HDR iPhone, phải chuyển về SDR trước khi dựng.
3. Tạo dự án và chép nguyên liệu:
   ```bash
   npm run new-video -- <ten-video>
   ```
   Video chính → `video-projects/<ten-video>/assets/raw.mp4`, ảnh/clip phụ → `video-projects/<ten-video>/assets/`.

### Bước 2: Cắt lặp, vấp, khoảng lặng (duyệt trước khi cắt)
Quy trình giống skill ironman: **dò hai lớp trên bản gốc → duyệt bảng cắt → cắt → dò lại trên bản sạch → nghe duyệt**. Không cắt thẳng khi chưa duyệt.

```bash
# 2.1. Lớp 1 trên bản GỐC — câu nói lại, lặp từ, ậm ừ, khoảng lặng dài từ 0,6 s (CHỈ DÒ, chưa --apply):
.venv/Scripts/python.exe scripts/detect-retakes.py video-projects/<ten-video>/assets/raw.mp4 \
  --fillers --pauses 0.6 --keep-gap 0.2 -o video-projects/<ten-video>/assets/cuts-de-xuat.json

# 2.2. Lớp 2 trên bản GỐC — chữ bị Whisper "nuốt" (SWALLOWED-WORD), lặp ngắn đầu/cuối câu (PREFIX/TAIL):
.venv/Scripts/python.exe scripts/stumble-check/detect_stumbles.py video-projects/<ten-video>/assets/raw.mp4 \
  -o video-projects/<ten-video>/assets/stumbles-raw.json
```

**2.3. Gộp bảng cắt rồi dừng để duyệt (🛑 Duyệt cắt):**
- Thêm các cờ thật của `stumbles-raw.json` vào mảng `cuts` của `cuts-de-xuat.json` (mỗi dòng: `start`, `end` theo giây bản gốc, `category`, `reason`). Cắt tại chỗ lặng gần nhất, chừa 0,15–0,25 giây nhịp thở.
- Có kịch bản thì đối chiếu để tách câu nói lại thật khỏi chỗ **cố ý lặp để nhấn mạnh** và tiêu đề phần đọc lạc vào (ví dụ "Phần 4.").
- Không cắt vấp một chữ dưới 0,35 giây và từ láy ("dần dần", "từ từ") trên khung hình tĩnh.
- Trình bảng: thời điểm, câu bỏ, câu giữ, nguồn cờ (retakes / stumbles / khoảng lặng), dòng nghi báo nhầm. **Chờ duyệt rồi mới cắt.** Sửa `cuts-de-xuat.json` theo ý người dùng.

```bash
# 2.4. Cắt theo bảng đã duyệt (20 ms làm mờ âm ở mỗi điểm nối, cân hai tai; chuẩn âm lượng để ở bước xuất):
.venv/Scripts/python.exe scripts/detect-retakes.py video-projects/<ten-video>/assets/raw.mp4 \
  --cuts video-projects/<ten-video>/assets/cuts-de-xuat.json \
  --apply video-projects/<ten-video>/assets/clean.mp4 --dual-mono

# 2.5. Dò lại CẢ HAI lớp trên bản SẠCH. Yêu cầu: 0 SWALLOWED-WORD, 0 lặp thật còn sót:
.venv/Scripts/python.exe scripts/detect-retakes.py video-projects/<ten-video>/assets/clean.mp4 --fillers
.venv/Scripts/python.exe scripts/stumble-check/detect_stumbles.py video-projects/<ten-video>/assets/clean.mp4
# Còn sót thì thêm dòng vào cuts-de-xuat.json (giây theo bản GỐC), cắt lại từ raw.mp4 ở 2.4, dò lại 2.5.

# 2.6. Transcript bản đã cắt, thời gian từng chữ căn theo âm thanh (phụ đề, beat sheet, xuất CapCut):
.venv/Scripts/python.exe scripts/transcribe-whisperx.py video-projects/<ten-video>/assets/clean.mp4 \
  -o video-projects/<ten-video>/assets/transcript.json
```

**2.7. Nghe duyệt `clean.mp4` (🛑 bắt buộc):** gửi `clean.mp4` kèm bảng cắt đã thực hiện để người dùng nghe các điểm nối. Chưa duyệt thì không sang Bước 3b, không làm hình.

Kiểm chứng một chỗ nối bằng âm thanh thật: `whisperx-align/.venv/Scripts/python.exe whisperx-align/energy-window.py <file> <giây-bắt-đầu> <giây-kết-thúc>` in độ to từng 50 ms; chỗ ngừng thật thường dưới khoảng −35 dB.

Vì sao dùng `transcribe-whisperx.py`: thời gian chữ của faster-whisper thường lệch sớm 0,3–0,5 giây và nối liền qua chỗ ngừng; whisperX căn lại theo âm thanh (offline, chỉ dùng `whisperx.align()`, mô hình `dragonSwing/wav2vec2-base-vietnamese` Apache-2.0, không silero torch.hub, không pyannote). Môi trường riêng nằm ở `whisperx-align/` (cài bằng `install.ps1`), đừng cài whisperX bản đầy đủ.

### Bước 3: Quét mặt, tính vùng an toàn cho phụ đề
```bash
.venv/Scripts/python.exe scripts/detect-face-safezone.py run video-projects/<ten-video>/assets/clean.mp4 \
  --platform tiktok,shorts --out-dir video-projects/<ten-video>/assets/safezone
# Ảnh kiểm tra: video-projects/<ten-video>/assets/safezone/xem-truoc-layout.png (Đỏ = mặt, Xám = giao diện app, Xanh = vùng phụ đề)
```

### Bước 3b: Phân tích bản cắt thô, đề xuất phương án
Luôn chạy sau cắt thô. Có video mẫu thì Phương án 1 là bản "theo mẫu" từ Bước 0.

1. **Đọc luật kênh trước:** hồ sơ kênh `../kenh/<ten-kenh>.md` và `../kaizen/USER_PREFERENCES.md` nếu có. Phương án nào trái luật kênh thì ghi rõ "thử khác gu" và lý do.
2. **Đo bằng số liệu:** thời lượng; khung dọc/ngang; số chữ và tốc độ nói (chữ/phút) từ `transcript.json`; số chỗ ngừng ≥ 0,15 giây; các đoạn nói liền > 2,5 giây chưa có điểm nhấn; vị trí mặt từ Bước 3. Cần số liệu nhịp hình, âm lượng thì chạy `rea-video survey` trên `clean.mp4` vào `../output/rea/<ten-video>/ban-tho/`.
3. **Đọc nội dung:** lời hứa của Hook; dạng bài (liệt kê bước, kể chuyện, trước/sau, phản biện sai lầm); câu có con số, tên công cụ, ví dụ cụ thể; ảnh/clip đã có và chỗ còn thiếu.
4. **Soát lỗi nội dung** (chỉ đề xuất, có mốc giây): Hook muộn hoặc yếu, mở đầu dài, đoạn lan man hoặc trùng ý, nên đảo đoạn nào.
5. **Đề xuất 2–3 phương án khác nhau rõ rệt**, mỗi phương án dựa trên một gói phong cách (`docs/phong-cach-video/`), có thể dùng thêm skill `viet-video-style` và `docs/shotcraft-the-cong-thuc-shot.md`. Nên có một phương án **nhanh** (xuất CapCut) và một phương án **đầu tư** (HyperFrames); thêm phương án **thử mới** nếu hợp. Mỗi phương án:

   | Mục | Nội dung |
   |---|---|
   | Ý tưởng | Một câu, vì sao hợp video này (dựa trên số liệu) |
   | Gói phong cách | Tên gói và điểm điều chỉnh theo hồ sơ kênh |
   | Hook 3 giây | Câu/tiêu đề cụ thể và hình mở đầu |
   | Hình ảnh theo nhịp | Mốc giây → cảnh, card, ảnh, B-roll (5–8 dòng) |
   | Phụ đề | Kiểu chữ, vị trí, màu nhấn (theo gói) |
   | Âm thanh | Nhạc nền, SFX ở mốc nào |
   | Cần chuẩn bị thêm | Ảnh cần tạo (kèm prompt), B-roll, cảnh quay bổ sung |
   | Cách xuất & công sức | Cách xuất A (CapCut) hay B (HyperFrames); ít / vừa / nhiều |

6. **Khuyến nghị một phương án** kèm lý do. Ghi tất cả vào mục "Phương án triển khai" trong `video-projects/<ten-video>/DESIGN.md`.

### 🛑 Chốt Duyệt 1: Chọn phương án
Trình bày: tóm tắt phần cắt (số đoạn, thời lượng trước/sau, kết quả dò lại); ảnh vùng phụ đề `xem-truoc-layout.png`; bảng "Học từ video mẫu" (nếu có); lỗi nội dung; 2–3 phương án và khuyến nghị. Người dùng chọn hoặc trộn. Chưa chọn thì chưa dựng hình.

### Bước 4: Beat sheet theo phương án đã chọn
Đọc `transcript.json`, đọc mục "Thông số cho lam-video" của gói phong cách đã chọn, lập beat sheet trong `DESIGN.md`. Khung mặc định cho video hướng dẫn/liệt kê:
- **Hook (0–3 s):** tiêu đề 4–6 chữ + cảnh mở.
- **Bối cảnh (3–6 s):** vấn đề hoặc sai lầm phổ biến.
- **Mở vòng (6–9 s):** báo trước có mấy ý (thanh tiến trình nếu gói phong cách dùng).
- **Các ý:** khớp từng ảnh/clip trong `input/` vào đúng giây người nói nhắc tới; chỗ cần biểu đồ/thẻ chữ thì chọn card trong `style-library/registry.json` đúng gói phong cách.
- **Kết quả:** trả lời lời hứa ở Hook.
- **Kêu gọi:** câu cuối.

Video kể chuyện, chiêm nghiệm hay phỏng vấn không cần ép vào khung này: theo nhịp của gói phong cách và nội dung. Có bảng "Học từ video mẫu" thì áp các điểm "làm theo / điều chỉnh".

### 🛑 Chốt Duyệt 2 & Bước 5: Xuất
Hỏi chọn cách xuất (mặc định **A**, trừ khi phương án đã chọn ghi B):

- **Cách xuất A — Đẩy sang CapCut PC (`npm run export:capcut`):**
  1. Có card trong `style-library/` thì render chúng thành clip 4–6 s (`renders/mg-01.mp4`…).
  2. Nhắc tắt CapCut nếu đang mở, rồi chạy (`--polish-audio` lọc tạp âm và chuẩn −14 LUFS, chỉ làm một lần ở đây):
     ```bash
     npm run export:capcut -- --video video-projects/<ten-video>/assets/clean.mp4 \
       --transcript video-projects/<ten-video>/assets/transcript.json \
       --name "<Ten-Du-An>" --hook "<Tieu-De-Hook-4-6-Chu>" \
       --steps "Bước 1/3,Bước 2/3,Kết quả 3/3" \
       --broll <giay_bat_dau>:<duong_dan_anh_hoac_clip> --polish-audio
     ```
     Bỏ `--steps` nếu gói phong cách hoặc hồ sơ kênh không dùng thanh tiến trình. Mặc định của bản xuất: zoom mở đầu 1.16x→1.0x, punch-in 1.15x ở câu có số/từ khoá, đẩy chậm 1.0x→1.08x ở câu dài hơn 2,5 s, phụ đề tô màu; hồ sơ kênh có thể tắt hoặc chỉnh (ví dụ không punch-in khi ảnh đang hiện).
  3. Báo người dùng mở CapCut xem project `<Ten-Du-An>` rồi bấm **Export**.

- **Cách xuất B — Dựng và xuất MP4 bằng HyperFrames:**
  1. Lọc âm và chuẩn âm lượng một lần: `npm run polish:audio -- --input video-projects/<ten-video>/assets/clean.mp4 --output video-projects/<ten-video>/assets/clean-polish.mp4`, dựng trên `clean-polish.mp4`.
  2. Dựng `index.html` và `compositions/` trong `video-projects/<ten-video>/` theo gói phong cách.
  3. Kiểm tra bắt buộc:
     ```bash
     node scripts/preflight.mjs video-projects/<ten-video>
     node scripts/validate-beat-sync.mjs video-projects/<ten-video>
     npx hyperframes lint video-projects/<ten-video>
     ```
  4. Xuất `renders/draft.mp4`, duyệt, rồi `renders/final.mp4`.

Xong thì chép bản cuối ra `../output/<ten-video>/final.mp4`.

### Sau khi xuất
1. **Có video mẫu:** chạy `rea-video survey` trên bản của mình (cách xuất A: bản người dùng export từ CapCut) vào `../output/rea/<ten-video>/ban-cua-minh/`, lập bảng tiếng Việt **video mẫu / bản của mình / chênh lệch / nên sửa gì** (nhịp cắt, Hook, phụ đề, SFX, nhạc, loại cảnh). Chỉ đề xuất, sửa khi người dùng đồng ý.
2. **Luôn làm — ghi KAIZEN:** mọi lần người dùng sửa, từ chối hay nhắc lại một điều trong video này, ghi thành luật vào hồ sơ kênh `../kenh/<ten-kenh>.md` (luật riêng kênh) hoặc `../kaizen/USER_PREFERENCES.md` (luật chung), kèm ngày và video. Không có gì mới thì ghi "không có luật mới".
