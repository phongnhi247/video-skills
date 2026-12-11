# Cài rea-video (phân tích video mẫu)

rea-video ([JuneYaooo/rea-video](https://github.com/JuneYaooo/rea-video)) mổ xẻ một video theo từng cảnh: quay thật hay AI, phụ đề, SFX, nhịp cắt. Bộ lõi không kèm mã nguồn của nó; cài riêng theo bản đã kiểm tra bảo mật.

## Cài (Windows, cần Python 3.12, ffmpeg, git)

```powershell
git clone https://github.com/JuneYaooo/rea-video ../tools/rea-video
git -C ../tools/rea-video checkout 83bb000
python -m venv ../tools/rea-video/.venv
../tools/rea-video/.venv/Scripts/python.exe -m pip install -e ../tools/rea-video
../tools/rea-video/.venv/Scripts/rea-video.exe --help
```

- Chỉ dùng commit `83bb000` (đã soát bảo mật ngày 11/12/2026). Không chạy `install_skill.sh` và không cập nhật lên nhánh main khi chưa soát lại.
- Đăng ký skill: chép `../tools/rea-video/.agents/skills/rea-video` (hoặc thư mục skill trong repo) vào `.claude/skills/rea-video` và `.agents/skills/rea-video`, rồi thêm vào đầu `SKILL.md` các lưu ý bên dưới.

## Lưu ý khi dùng (thêm vào đầu SKILL.md của rea-video)

- CLI gọi bằng đường dẫn đầy đủ `../tools/rea-video/.venv/Scripts/rea-video.exe`.
- Báo cáo và câu trả lời bằng tiếng Việt: chạy `--lang en`, rồi dịch `report.md` thành `report_vi.md` trong cùng thư mục, giữ nguyên số liệu, mốc thời gian, tên file.
- OCR và ASR của công cụ không đọc được tiếng Việt có dấu: lấy chữ và lời thoại từ file `.srt` có sẵn, hoặc để AI đọc khung hình.
- Không bật `--vlm` (gửi video lên Gemini) và không chạy `remake-run` (tốn phí) khi chưa được đồng ý rõ ràng.
- Đầu ra đặt ở `../output/rea/<ten-video>/`.
