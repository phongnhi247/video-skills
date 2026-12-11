# video-skills — Bộ lõi dựng video talking-head tiếng Việt

Bộ skill và công cụ để AI (Claude Code, Codex, Google Antigravity qua Orca) dựng video người nói: cắt lặp/vấp/khoảng lặng có bảng duyệt, transcript căn thời gian từng chữ, quét mặt đặt phụ đề, gợi ý phương án theo phong cách, rồi xuất sang CapCut hoặc render MP4 bằng code (HyperFrames).

Đây là **lõi dùng chung**, không chứa phong cách hay luật riêng của kênh nào. Mỗi kênh có thể có một repo riêng chứa hồ sơ kênh + gói phong cách, và lấy lõi này về bằng lệnh cài.

## Có gì bên trong

| Nhóm | Skill / công cụ |
|---|---|
| Quy trình trọn gói | `lam-video` (input → cắt → phương án → CapCut/MP4), `edit-video`, `short-form-edit` |
| Cắt | `cut-silences`, `cut-mistakes`, `scripts/detect-retakes.py` (lặp, vấp, ậm ừ, khoảng lặng; `--cuts` cắt theo bảng đã duyệt), `scripts/stumble-check/detect_stumbles.py` (chữ bị Whisper nuốt) |
| Transcript | `scripts/transcribe-whisperx.py`: faster-whisper + whisperX chỉ-căn-thời-gian, chạy offline (`whisperx-align/`) |
| Dựng bằng code | `hyperframes`, `gsap`, `hyperframes-cli`, `hyperframes-registry`, `hyperframes-video-beats`, `make-a-video`, `motion-showreel`, `website-to-hyperframes`, `video-storytelling` |
| Phong cách | `style-library` (card động Vox, Kallaway + khung `_blueprint`), `style-templates`, `docs/phong-cach-video/` (4 gói, mỗi gói có mục "Thông số cho lam-video"), `viet-video-style`, `docs/shotcraft-the-cong-thuc-shot.md` |
| Âm thanh | `models/sfx/` (8 SFX tự tạo), `npm run polish:audio` (lọc tạp âm, −14 LUFS) |
| Hình | Quét mặt + vùng phụ đề (`detect-face-safezone.py`), tách nền (`npm run remove-bg`, tự tải mô hình RVM), làm đẹp da |
| Xuất | `npm run export:capcut` (zoom, keyframe, phụ đề màu, SFX), `cutcli/` (tạo draft CapCut), HyperFrames render |
| Viết | `humanizer` (sửa văn bớt giọng AI cho kịch bản, caption) |
| Phân tích video mẫu | Hướng dẫn cài rea-video bản đã soát: `docs/cai-rea-video.md` |

## Cài đặt (Windows)

Cần sẵn: git, Node.js 20+, ffmpeg, [uv](https://docs.astral.sh/uv/). Có card NVIDIA thì nhanh hơn nhiều; không có vẫn chạy bằng CPU.

```powershell
git clone <địa-chỉ-repo-này> video-skills
cd video-skills
powershell -ExecutionPolicy Bypass -File scripts/cai-dat.ps1
```

Đặt repo ở đường dẫn ngắn (ví dụ `D:\video\video-skills`): Windows giới hạn đường dẫn 260 ký tự và whisperX có file nằm rất sâu; lệnh cài sẽ dừng nếu thư mục dài quá 60 ký tự mà máy chưa bật đường dẫn dài.

Lệnh cài làm 4 việc: gói Node, môi trường Python `.venv`, whisperX riêng trong `whisperx-align/.venv` (kèm mô hình tiếng Việt `dragonSwing/wav2vec2-base-vietnamese`), và đồng bộ skill sang `.agents/skills/`.

## Dùng với AI

- **Claude Code:** mở thư mục repo, skill nằm ở `.claude/skills/`.
- **Codex / Google Antigravity (kể cả qua Orca):** skill nằm ở `.agents/skills/` (Antigravity đọc thư mục này trong workspace). Sửa skill ở `.claude/skills/` rồi chạy `npm run sync:skills`.
- Nói tự nhiên, ví dụ: "dựng video trong input/meo-excel theo lam-video".

## Thư mục làm việc

Các thư mục sau nằm **cạnh** repo (không nằm trong repo, không bị đẩy lên):

```text
<thư-mục-cha>/
├── video-skills/        # repo này (chạy mọi lệnh ở đây)
├── input/<ten-video>/   # video gốc, ảnh, kịch bản
├── output/<ten-video>/  # thành phẩm
└── kenh/<ten-kenh>.md   # hồ sơ kênh (mẫu: docs/mau-ho-so-kenh.md)
```

## Âm thanh và nhạc

Repo chỉ kèm 8 SFX tự tạo. Kho SFX lớn (ví dụ bộ Quạ HD) và nhạc nền phải tự tải theo giấy phép của nơi phát hành, đặt vào `models/sfx/qua-hd/` và `models/bgm/`; hai thư mục này không được đưa lên git.

## Giấy phép

- Phần gốc từ Herk Edit Kit: MIT + giấy phép dùng trong `licenses/` (giữ nguyên khi phát tán lại). HyperFrames: `licenses/HYPERFRAMES-LICENSE`.
- Mô hình tách nền RVM tải từ bản phát hành gốc của [RobustVideoMatting](https://github.com/PeterL1n/RobustVideoMatting) theo giấy phép của dự án đó, không kèm trong repo.
- Mô hình căn thời gian `dragonSwing/wav2vec2-base-vietnamese`: Apache-2.0.
- rea-video, cutcli (`cut_cli` trên npm) và các công cụ bên thứ ba khác theo giấy phép riêng của chúng.

## Cập nhật từ máy gốc (dành cho người bảo trì)

Nội dung repo được chép từ thư mục làm việc riêng theo danh sách cho phép `tools/public-manifest.json`:

```powershell
python tools/sync-public.py           # chép + dựng lại registry + sinh .agents + soát lộ dữ liệu
python tools/sync-public.py --check   # chỉ soát
```

Chỉ đẩy lên khi bước soát báo "Sạch".
