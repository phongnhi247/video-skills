# Thư viện "thẻ công thức shot" của video-shotcraft (bản tham khảo tiếng Việt)

Tài liệu này tóm tắt phần đáng học của repo video-shotcraft để bổ sung cho `herk-edit-kit/style-library` và cho các video Remotion (mini-talk). Repo chỉ được clone về để đọc, **không cài thành skill**.

- **Vị trí bản clone:** `_thu-nghiem/video-shotcraft` (commit `24243ef`, 09/12/2026, đã kiểm tra bảo mật ngày 11/12/2026).
- **Thẻ công thức:** `references/shots/<nhóm>/<tên>.md` — 124 thẻ, viết bằng tiếng Trung.
- **Mã mẫu chạy được:** `demos/<nhóm>/<tên>/` — Remotion (React/TSX).
- **Xem trước video từng thẻ:** mở `gallery/library.html`, hoặc trang gallery trực tuyến của tác giả (vincentwei1021.github.io).
- **Giấy phép:** Apache-2.0. Được dùng lại và sửa, kể cả mục đích thương mại, miễn giữ ghi công. Riêng file âm thanh Freesound theo giấy phép CC BY của từng file, phải ghi tên tác giả. `references/shots/ATTRIBUTION.md` ghi rõ các thẻ được viết lại từ đầu theo cách làm của video tham khảo, không chứa hình hay thương hiệu gốc. Khi mình học theo cũng giữ nguyên tắc đó: lấy kỹ thuật, không chép hình ảnh, thương hiệu.

## 1. Vì sao "thẻ công thức" đáng học

Card trong `style-library` hiện mô tả **trông ra sao** (style.json, tokens, slot). Thẻ của shotcraft mô tả thêm **chuyển động hoạt động thế nào và chỉnh ra sao**: thông số theo khung hình, biên độ an toàn, chỉnh quá tay thì hỏng kiểu gì, và các lỗi đã gặp. Nhờ vậy AI dựng lại một hiệu ứng ở dự án mới mà không phải mò lại từ đầu.

Mỗi thẻ có cùng một khung:

| Phần | Nội dung |
|---|---|
| Đầu thẻ (frontmatter) | `name`, **một câu** mô tả hiệu ứng, **khi nào dùng**, **thời lượng** (giây và số khung @30fps), **mức năng lượng** (thấp / trung / cao / đỉnh) |
| Ý đồ | Hiệu ứng giải quyết việc gì, khi nào nên nhường cho hiệu ứng khác |
| Lõi chuyển động | Công thức cụ thể: easing, số khung, khoảng giãn giữa các phần tử, kênh nào chạy chung một tiến độ |
| Bảng thông số | Giá trị điển hình + **cảm giác khi chỉnh**: dưới ngưỡng nào thì không thấy, trên ngưỡng nào thì hỏng |
| Lỗi đã gặp | Các bẫy khi thay nội dung thật (đổi số chữ, đổi ngôn ngữ, đổi khung hình) |
| Mã tham khảo | Đường dẫn tới demo chạy được |

Ngoài ra có `references/sequences/promo-energy-arc.md`: một **đường cong năng lượng cho cả video** (mở thấp, dựng nhân vật chính, leo thang xen "thẻ chữ thở", kết ở đỉnh). Ý tưởng dựng khung năng lượng trước rồi mới chọn shot có thể áp cho Reels, dù tỷ lệ phần trăm trong file là cho video quảng cáo sản phẩm 30–60 giây.

## 2. Mẫu thẻ công thức tiếng Việt (dùng cho card mới của style-library)

Đề xuất: mỗi card mới trong `style-library` có thêm một file `<card-id>.recipe.md` theo mẫu dưới. Mẫu này không thay `style.json` mà bổ sung phần "vì sao và chỉnh thế nào".

```markdown
---
name: <card-id>
mot-cau: <hiệu ứng làm gì, có số liệu chính>
khi-dung: <ngữ cảnh: hook, nêu số liệu, chuyển ý, CTA...>
thoi-luong: <giây> (<số khung>@30fps)
nang-luong: thấp | trung | cao | đỉnh
---

## Ý đồ
<Giải quyết việc gì; khi trong video đã có hiệu ứng nặng thì có nên nhường không>

## Lõi chuyển động
- <easing GSAP tương ứng, số khung, khoảng giãn, kênh nào dùng chung một tiến độ>

## Bảng thông số
| Thông số | Giá trị điển hình | Cảm giác khi chỉnh |
|---|---|---|

## Lỗi đã gặp
- <bẫy khi đổi nội dung thật, đặc biệt với tiếng Việt có dấu và khung dọc 1080x1920>

## Mã tham khảo
<đường dẫn card .html / demo>
```

**Lưu ý khi chuyển thông số từ shotcraft sang HyperFrames/GSAP:**
- Số khung ở 30fps chia 30 ra giây. Ví dụ 4f giãn cách bằng 0,133 giây, 22f bằng 0,733 giây.
- `EASE.out` cấp quint tương ứng GSAP `power4.out`. Back-out tương ứng `back.out(1.4)` đến `back.out(1.7)`.
- Demo của shotcraft là Remotion. Với mini-talk (cũng là Remotion) có thể đọc thẳng file TSX trong `demos/`.
- Nhiều thẻ ghi bẫy "tiếng Trung không có dấu cách nên phải tự chia cụm 3–5 phần". Tiếng Việt thì ngược lại: `split(' ')` sẽ cắt **từng âm tiết**, quá vụn. Nên chia theo **cụm từ có nghĩa** ("tư duy", "dòng chảy"). Chữ có dấu cũng cần chừa khoảng trên và dưới dòng lớn hơn chữ Latin không dấu.

## 3. Danh mục 124 thẻ (dịch tóm tắt)

**Cột Khung:** *Cả hai* = dùng được cho video ngang 16:9 và dọc 9:16, chỉ cần chỉnh cỡ chữ và độ dài dòng. *Dựng lại* = công thức chuyển động dùng được, nhưng bố cục trái–phải hoặc trục ngang phải đổi thành trên–dưới khi làm dọc. *Ngang* = cần khung rộng (giao diện máy tính, tường nhiều cột), không nên dùng cho video dọc. Tổng: 83 thẻ Cả hai, 17 thẻ Dựng lại, 24 thẻ chỉ Ngang. Mọi demo gốc đều làm ở 1920x1080.

⭐ = hợp với talking-head, Reels hoặc mini-talk (chữ, nhịp, chuyển cảnh, nhấn mạnh). Phần lớn thẻ còn lại thiên về quảng cáo phần mềm (giao diện, con trỏ chuột, dashboard). Năng lượng: T = thấp, TB = trung bình, C = cao, A = thẻ gom nhiều kiểu.

### Chữ (typography) — 22 thẻ
| Thẻ | Năng lượng | Khung | Mô tả |
|---|---|---|---|
| ⭐ blur-slide | T | Cả hai | Tiêu đề hiện từng từ: trượt lên + hết mờ + hiện dần, ba kênh dùng chung một easing; tiêu đề phụ chồng nhịp vào. Cách hiện chữ "mặc định chuyên nghiệp". |
| brace-expand | TB | Cả hai | Cặp ngoặc nhọn bật ra hai bên, chữ lộ ra như kéo màn. |
| countdown-arc-scatter | C | Dựng lại | Mặt đồng hồ số quay rồi dừng gấp, một số rơi vào làm chữ đầu của tiêu đề. |
| document-typewriter-reveal | T–TB | Ngang | Cả trang tài liệu tự "gõ" ra sau con trỏ, camera lùi dần. |
| flying-words | C | Cả hai | 22 từ khoá bay từ xa sát qua camera theo trục z. |
| ⭐ glitch-cycle | TB–C | Cả hai | Một dòng luân phiên 4 cụm trạng thái, đầu và cuối mỗi cụm bị nhiễu ký tự. |
| gradient-word-sweep | C | Cả hai | Dải sáng gradient quét qua từ khoá như "nạp năng lượng", kèm tia điện. |
| ⭐ lead-word-zoom-assemble | TB–C | Cả hai | Từ đầu to gấp 2,3 lần giữa màn hình, rồi thu về cỡ thường và trượt vào hàng. |
| ⭐ marker-underline-title | T | Cả hai | Tiêu đề đứng yên, gạch chân bút dạ dưới từ khoá vẽ nhanh từ trái sang phải. |
| ⭐ outline-word-fill | C | Cả hai | Từ viền rỗng co từ 3,2 lần về chỗ, vòng tròn nét đứt bao quanh và tự xoay. |
| ⭐ paper-title-card | T | Cả hai | Một câu in lên giấy từng từ, một từ in nghiêng màu nhấn, kết bằng gạch ngang. Dùng làm "thẻ chữ thở" giữa các đoạn. |
| pill-chip-slot-cycle-handled | TB | Cả hai | Câu cố định, từ trong viên thuốc tối màu cuộn dọc đổi liên tục, viên co giãn theo độ dài chữ. |
| ⭐ pill-slot-cycle | TB | Cả hai | Thân câu đứng yên, nhãn cuối câu đổi mỗi ~0,7 giây kiểu máy xèng. |
| text-column-converge | TB–T | Dựng lại | Hai từ đối đầu hai bên màn hình, đổi liên tục, cuối cùng mới khép lại. |
| ⭐ title-demote-to-label | T–TB | Cả hai | Tiêu đề lớn đứng một nhịp rồi thu nhỏ bay lên góc trái thành nhãn mục, nội dung mọc bên dưới. |
| ⭐ type-assembly-moves | A | Cả hai | Ba kiểu gom chữ: tách từng chữ bay lên, nét chữ trôi về ghép, … |
| type-entrance-moves | TB–C | Cả hai | Ký tự rơi theo trọng lực, nảy, nghiêng rồi cùng đứng thẳng. |
| ⭐ type-rhythm-sync | A | Cả hai | Chữ theo âm thanh: độ đậm phồng theo nhịp trống; tô màu kiểu karaoke theo lời. |
| ⭐ typewriter-moves | TB–T | Cả hai | Gõ chữ "sửa lời": gõ từ tầm thường, ngập ngừng, xoá, gõ nhanh từ đắt giá. |
| ⭐ vertical-word-roll-blur-cycle | TB | Cả hai | Từ cuối câu thành cuộn dọc, đổi 3 lần mỗi lần 0,55 giây, nhanh trước chậm sau có vượt nhẹ. |
| word-relay-filmstrip | TB–T | Dựng lại | Cột thẻ trang trái cuộn từng nấc, chữ lớn bên phải tiếp sức đổi động từ. |
| word-relay-geometry | TB–C | Cả hai | Ba từ lợi ích, mỗi từ đi kèm một bộ hình học riêng chạy tiếp sức. |

### Nhịp (rhythm) — 8 thẻ
| Thẻ | Năng lượng | Khung | Mô tả |
|---|---|---|---|
| ⭐ beat-cut-moves | C | Cả hai | Cắt cứng làm nhạc cụ: ba lần chớp trắng, mỗi lần cắt một khung khác của cùng cảnh (toàn → thẻ → cận). |
| beat-step-list-theme-cycle | C | Cả hai | Danh sách tính từ nhích từng nhịp, viên giữa "đón" từ mới và đổi màu, nền đổi theo. |
| panel-grid-moves | TB–C | Dựng lại | Chia khung kiểu truyện tranh: ba góc máy cùng chủ thể, ba ô dừng hình rồi ô cuối chiếm màn. |
| quad-split-parallel-scenes | C | Dựng lại | Cắt cứng thành 4 ô, mỗi ô chạy một cảnh nhỏ riêng, lệch nhịp 3–6 khung. |
| ⭐ rhythm-interrupt-moves | A | Cả hai | Phá nhịp: jump-cut punch-in ba bậc, cùng bố cục, nhảy phóng to không chuyển tiếp. |
| sakuga-timing-shift | TB–C | Cả hai | Chuyển động giật cục mỗi 3 khung một bước, đến cao trào chuyển sang mượt từng khung. |
| ⭐ speed-ramp-freeze | TB–C | Cả hai | Dừng hình để chú thích: đang chạy → đóng băng, khoanh chú thích → chạy tiếp. |
| ⭐ trailer-grammar-moves | A | Cả hai | Ngữ pháp trailer: hook cắt nhanh 3 cảnh × 9 khung + một nhịp đen im lặng, rồi vào tiêu đề. |

### Chuyển cảnh (transition) — 15 thẻ
| Thẻ | Năng lượng | Khung | Mô tả |
|---|---|---|---|
| ⭐ bottom-push-stack-wipe | TB | Cả hai | Cảnh mới cả nền đẩy từ đáy lên, hất cảnh cũ ra ngoài; mỗi chương một màu nền bão hoà. |
| card-flip-reveal | TB–C | Cả hai | Thẻ lật 180° theo trục Y, vệt sáng chạy theo góc, mặt sau lộ kết quả lớn. |
| card-flock-tumble | Rất cao | Cả hai | Ba thẻ trang lật bay thành bậc thang, xoay chậm, rồi hút vào giữa và nổ. |
| circle-match-iris | TB–C | Cả hai | Vòng tròn mở ra từ tâm một phần tử tròn, cảnh mới khớp đúng vòng đó (match cut). |
| gradient-transition | T | Cả hai | Nền chuyển mượt giữa gradient tuyến tính, toả tròn và hình nón. |
| line-carry-transition | TB | Dựng lại | Thanh tiến độ cảnh A kéo dài ra, camera theo đường, đường rẽ góc vẽ thành khung cảnh B, không cắt. |
| mosaic-reframe | TB | Ngang | 12 ô biến hình liên tục giữa lưới đều, mosaic và thác chéo. |
| page-turn-transitions | TB–C | Cả hai | Chuyển cả trang: trang cũ tách đôi như cửa chuồng, trang mới tiến lên. |
| ⭐ print-texture-transitions | TB | Cả hai | Chất liệu in: mực loang ăn dần cảnh cũ. |
| ⭐ shot-transitions | Tuỳ | Cả hai | Ba kiểu trao cảnh: đẩy vào chảy trắng, whip-pan (lia nhanh, phanh gấp), mask-wipe xuyên cửa sổ. Chọn theo độ chênh năng lượng. |
| tear-streak-transitions | C | Cả hai | Xé nhiễu: 16 dải ngang lệch rung rồi cắt cứng. |
| ⭐ transition-hidden-cut | Tuỳ | Cả hai | Giấu điểm cắt: che bằng tiền cảnh, va chạm mở màn, lóe sáng ấm; cắt nằm trong 1–3 khung khán giả không thấy. |
| ⭐ transition-travel | Tuỳ | Cả hai | Chui qua chữ: nét chữ của tiêu đề chương khổng lồ là cửa sổ, camera chui vào để đổi cảnh. |
| white-flash-logo-simplify-cut | TB–C | Cả hai | Logo kim loại lỏng nổ chớp trắng, khi sáng hạ xuống đã thành logo phẳng. |
| ⭐ wipe-transitions | TB | Cả hai | Xoá hình học: 12 lá rèm 3D lật lệch nhịp thành sóng. |

### Camera — 10 thẻ
| Thẻ | Năng lượng | Khung | Mô tả |
|---|---|---|---|
| basic-3d-scene | TB | Ngang | Trình chiếu không gian kiểu impress.js: camera bay lần lượt tới từng thẻ trong không gian 3D. |
| ⭐ crash-zoom-punch | C | Cả hai | Từ toàn cảnh đẩy gấp vào cận trong 6 khung, kết thúc vượt rồi bật lại hoặc va dừng rung màn. |
| cursor-flyover | TB | Ngang | Nhìn toàn trang rồi bay tới 4 vùng tính năng, con trỏ chỉ và click. |
| ⭐ depth-layer-moves | TB | Cả hai | Thị sai nhiều lớp: 3 lớp trượt ngang khác tốc độ tạo chiều sâu, nhân vật chính nổi lên. |
| graze-face-tour | TB–C | Ngang | Camera bay là sát bề mặt giao diện. |
| overhead-camera-moves | A | Cả hai | Hai kiểu quay từ trên: ngẩng lên lộ cảnh; trượt ngang mặt bàn rồi lao xuống. |
| space-camera-moves | C | Cả hai | Bung tách linh kiện theo trục Z rồi ghép lại; drone lao xuống hạ cánh. |
| steep-tilt-glide | TB–C | Ngang | Trang dựng nghiêng 60° phối cảnh mạnh, tự trượt qua camera. |
| ⭐ tension-camera-moves | A | Cả hai | Camera cảm xúc: đóng băng xoay vòng (bullet-time), kéo lùi cô lập nhân vật. |
| terminal-3d | TB | Ngang | Ba cửa sổ terminal trong không gian, camera bay giữa chúng, mỗi cửa sổ gõ lệnh. |

### Số liệu (data) — 5 thẻ
| Thẻ | Năng lượng | Khung | Mô tả |
|---|---|---|---|
| ⭐ before-after-slider-scrub | TB | Dựng lại | Thanh so sánh trước/sau: vung mạnh rồi quét chậm, phần đã quét lộ bản mới. |
| ⭐ chart-live-moves | TB–C | Cả hai | Biểu đồ sống: đường dao động ký ghi theo thời gian thực có đỉnh đột biến, … |
| ⭐ gauge-readout-moves | TB–C | Cả hai | Đồng hồ đo: kim quét hết cung tự kiểm rồi rơi về giá trị thật; thước băng cuộn. |
| scroll-brake-moves | C | Cả hai | Cuộn dài tốc độ cao, giảm tốc theo hàm mũ, dừng đúng chỗ rồi nâng mục tiêu lên. |
| timeline-travel | TB–C | Dựng lại | Camera lướt dọc trục thời gian, mỗi mốc thẻ bật lên, mốc cuối dừng gấp đẩy vào. |

### Hiệu ứng (effects) — 15 thẻ
| Thẻ | Năng lượng | Khung | Mô tả |
|---|---|---|---|
| assemble-then-type-flyin | TB–C | Ngang | Khung linh kiện bay từ bốn phía ghép lại, rồi chữ xoay 3D bay vào chỗ. |
| aurora-bloom-bg-flip | Từ thấp | Cả hai | Đốm màu tím cam mềm dâng lên, nền tối sầm trong 0,36 giây, chữ hết mờ hiện ra. |
| brand-frame-snap | TB | Ngang | Khung viền màu thương hiệu mọc trước bao toàn màn, cửa sổ ghi màn hình rơi vào khung. |
| fui-hud-moves | TB–C | Cả hai | Tâm ngắm HUD: 4 góc chữ L bay vào, vượt rồi khoá vào mục tiêu. |
| glow-flyline-moves | A | Cả hai | Đốm sáng nền tối, đường bay nối các điểm. |
| icon-performance-moves | Tích tụ | Cả hai | Icon nhảy đòi chú ý, chạm đất bẹp, camera bị hút về. |
| impact-feedback | C | Cả hai | Phản hồi đòn đánh: đứng khung + số sát thương + combo; hiệu ứng đánh kiểu anime. |
| ⭐ light-play-moves | A | Cả hai | Ánh sáng: đèn rọi quét qua chữ; vệt sáng bóng chạy qua một điểm. |
| radial-ripple-phone-chips | T | Dựng lại | Vòng tròn đồng tâm thở như sóng nước, điện thoại giữa màn tự cuộn feed. |
| ⭐ riso-print-hits | C | Cả hai | Khung va chạm in lệch màu: tiêu đề dừng gấp tách thành hai bản màu riso, rung hai cái. |
| scan-bracket-sweep | TB–T | Cả hai | Tài liệu giữa màn, 4 góc ngoặc, dải quét sáng chạy qua lại 5 lần. |
| scanline-annotate-focus | TB | Ngang | Đường quét chạy qua trang, khối nào bị quét thì khung ngắm co lại vào khối đó. |
| scanline-assemble-flyin | TB–C | Ngang | Bảng bản vẽ trống, đường quét tới đâu linh kiện bay vào khớp tới đó. |
| ⭐ slam-entrance-moves | C | Cả hai | Ba kiểu nện vào: dừng phối cảnh kiểu Kanada, tỷ số nện xuống, … |
| ⭐ spotlight-sweep-moves | TB–T | Cả hai | Đèn rọi trong cảnh tối làm lộ nội dung: đèn tới thì sáng, đi thì tối. |

### Tương tác giao diện (interaction) — 11 thẻ
| Thẻ | Năng lượng | Khung | Mô tả |
|---|---|---|---|
| autolayout-gap-dial | TB | Dựng lại | Núm chỉnh khoảng cách đẩy bố cục, các khối bật lại bằng spring. |
| canvas-materialize-moves | TB | Ngang | Dòng trong bảng bay theo cung thành thẻ trên canvas. |
| chip-grid-single-select-blackout | TB–T | Cả hai | 5 chip lựa chọn, chọn một thì nền chuyển đen chữ trắng. |
| collab-cursor-moves | A | Ngang | Nhiều con trỏ cộng tác làm diễn viên quần chúng. |
| ⭐ glass-pill-dictation-typing | T | Cả hai | Viên kính bật ra, ánh ấm phủ bên trong, gõ đều câu đọc chính tả. |
| hashtag-to-pill-materialize | TB | Cả hai | Gõ "#từ", một khung cắt cứng thành nhãn viên thuốc rồi thu nhỏ vào trang. |
| picker-carousel-feature-cycle | TB | Cả hai | Bộ chọn dọc kiểu di động: viên tiêu điểm đứng yên, nội dung trôi qua và hút vào. |
| segmented-thumb-hero | TB | Dựng lại | Cận cảnh nút chuyển phân đoạn khổng lồ được bấm. |
| theme-switch-moves | A | Cả hai | Đổi theme: quét chéo đổi màu tại chỗ; gợn sóng bảng màu. |
| type-and-filter | TB | Ngang | Gõ tìm trên giao diện thật, lưới tự thu về một thẻ, click vào chi tiết. |
| ⭐ voice-waveform-live | TB | Cả hai | Sóng âm ghi âm thời gian thực: 64 vạch nhô theo lời nói, ngừng thì thành chấm. |

### Mở đầu (opening) — 11 thẻ
| Thẻ | Năng lượng | Khung | Mô tả |
|---|---|---|---|
| ⭐ brand-ink-open | T | Cả hai | Vẽ tâm ngắm bằng nét mực → in logo từng chữ → phụ đề gõ máy → đứng yên đủ 1 giây rồi bay tan. |
| crane-rise-reveal | TB–C | Ngang | Bắt đầu cận một dòng số liệu, camera nâng lên lùi xa tới khi dashboard phủ kín. |
| dataviz-landscape-open | T | Ngang | Bó đường dòng chảy trong tối nhập vào trục chính, camera bay chậm với độ sâu trường ảnh lớn. |
| fracture | C | Cả hai | 25 mảnh 3D gom thành poster theo sóng từ tâm, sáng chữ, rồi văng tung ra. |
| icon-field-colorize | TB | Cả hai | Lưới icon xám phủ màn, các dải màu thương hiệu quét xuống "thắp sáng" toàn cảnh. |
| ⭐ letterspace-materialize | T | Cả hai | Logo giãn chữ: mọi chữ cùng vẽ nét liên tục như viết tay rồi cùng khép thành từ. |
| magician-card-flourish | C | Cả hai | Chớp sao xanh 0,3 giây, thẻ bắn ra từ điểm sáng, tự xoay theo cung. |
| orbit-ring-title-open | TB | Ngang | 8 thẻ nội dung quay quanh elip, tiêu đề ở giữa. |
| spotlight-hero-card | TB | Cả hai | Đèn rọi trong rạp tối khoá vào một thẻ, thẻ nổi lên, chùm sáng chạy viền. |
| ⭐ stroke-segment-build | Thấp lên | Cả hai | Tiêu đề tách thành hơn chục nét rời sáng lộn xộn, 70% đầu không đọc được, nét cuối vào chỗ thì nghĩa "bật" ra. |
| ⭐ text-as-mask | TB–C | Cả hai | Chữ siêu đậm làm mặt nạ, bên trong lộ video; cuối cùng chữ phóng lao vào. |

### Kết (outro) — 6 thẻ
| Thẻ | Năng lượng | Khung | Mô tả |
|---|---|---|---|
| ⭐ grain-dissolve | TB–C | Cả hai | Cả dòng chữ vỡ thành hạt nhiễu sôi, rồi hạt tụ lại thành logo phát sáng lớn hơn. |
| logo-shrink-wordmark-lockup | TB | Cả hai | Vòng neon thu thành chữ O, đổi thành logo, logo dịch trái nhường chữ hiện từng ký tự. |
| neon-triple-marquee | TB–C | Ngang | Ba dòng chữ neon chạy ngược chiều trên tường gạch để tóm tắt. |
| outro-group-photo-launch | Đỉnh | Cả hai | Mọi yếu tố trong video bay tới "chụp ảnh chung" quanh logo kiểu buổi ra mắt. |
| ui-strip-away-outro | TB | Ngang | Kết kiểu trừ dần: giao diện bay hơi từ ngoài vào, chỉ còn nút bấm giữa màn phóng to. |
| ui-to-brand-morph | TB–C | Cả hai | Icon lật dẹt thành vạch rồi bung thành logo thương hiệu. |

### Giao diện xuất hiện (ui-entrance) — 21 thẻ
| Thẻ | Năng lượng | Khung | Mô tả |
|---|---|---|---|
| avatar-bracket-carousel | TB | Dựng lại | Câu điền chỗ trống "Your ___ agent", ảnh đại diện đổi trong khung ngắm. |
| bezier-source-converge-merge | TB | Dựng lại | 4 nguồn nối bằng đường cong bezier về một điểm hội tụ. |
| ⭐ card-stack | TB–C | Cả hai | Bộ thẻ bật từ dưới lên chồng lại, rồi xoè thành quạt. |
| carousel-3d | TB | Dựng lại | 8 thẻ xếp vòng tròn quay, mỗi 45° dừng một nhịp. |
| cloner-depth-echo | TB | Cả hai | Thẻ chính nhân bản 7 bóng mờ xếp theo chiều sâu rồi hút về. |
| deck-deal-flyin | C | Ngang | Chia bài: chồng thẻ bị quăng vào lưới, camera nâng theo. |
| ⭐ doc-park-left-pill-deal | T | Dựng lại | Tài liệu trượt sang trái chỉ còn lộ 35%, bên phải chia ba viên thuốc theo nhịp lời thoại. |
| ⭐ draw-svg-trace | TB | Cả hai | Nét mực có đầu bút chạy quanh viền phần tử để "khoanh tròn"; cũng dùng vẽ gạch chân tiêu đề. |
| element-body-moves | A | Cả hai | Cảm giác vật lý: thẻ nhấc lên thì bóng trên bàn to ra và nhạt đi. |
| integration-hub-map | TB–C | Ngang | Trang lật thành trung tâm, 5 icon tích hợp nối bằng ống sáng cầu vồng. |
| ⭐ list-reveal | T | Cả hai | Menu 6 mục hiện cách nhau 10 khung, vượt nhẹ, cả danh sách trôi lên đều. |
| ⭐ list-stack-press | TB | Cả hai | Thẻ danh sách bay lên chồng, mỗi thẻ đáp xuống nén cả chồng, bộ đếm nhảy theo. |
| neon-frame-forerun | TB–C | Ngang | Khung neon phối cảnh vẽ trước, trang sáng lên trong khung, linh kiện rơi xuống. |
| neon-frame-orbit-drop | TB–C | Ngang | Khung neon vẽ xong, camera xoay cung, mọi linh kiện cùng rơi xuống trong một khung. |
| page-waterfall-wall | TB | Ngang | Ảnh chụp trang cắt thành 3–4 cột cuộn ngược chiều trên tường ngả sau. |
| product-card-progressive-assemble | TB | Cả hai | Thẻ sản phẩm tự dựng từng trường: ảnh → tiêu đề → nhãn → giá gốc bị gạch, giá mới nổi lên. |
| radial-wave | TB–C | Cả hai | Lưới chấm sáng theo khoảng cách tới tâm sóng, vượt 1,5 lần rồi rơi về. |
| research-card-stack-scroll | TB–C | Cả hai | Thẻ bài báo cứ 12 khung bay một thẻ vào chồng. |
| row-embed | TB | Cả hai | Dòng nội dung hạ từ trên không, xoay phẳng, cạnh đáy loé một vệt màu nhấn khi khớp. |
| value-stagger-gradient | TB–C | Dựng lại | 16 cột xuất hiện lệch thời gian, đồng thời chiều cao, sắc màu, vị trí, độ mờ trải thành gradient. |
| wall-reveal-moves | TB | Dựng lại | Cả bức tường hiện tại chỗ: bento sáng từng ô; vẽ nét bản thiết kế. |

## 4. Chọn thẻ theo từng phong cách video

| Phong cách | Hợp | Tránh |
|---|---|---|
| **Talking-head full màn hình** (ảnh bật lên khi cần) | draw-svg-trace, list-reveal, card-stack, before-after-slider-scrub, crash-zoom-punch, rhythm-interrupt-moves (punch-in), marker-underline-title, pill-slot-cycle | Thẻ chiếm cả màn hình quá lâu, vì video cần thấy mặt người nói |
| **Mini-talk** (16:9, cảnh phim nâu trầm ghép lớp, Remotion) | depth-layer-moves (thị sai nhiều lớp, khớp kiểu ghép lớp ảnh), tension-camera-moves (kéo lùi cô lập), light-play-moves, spotlight-sweep-moves, blur-slide, paper-title-card, letterspace-materialize, grain-dissolve, transition-hidden-cut (lóe sáng ấm), print-texture-transitions | Toàn bộ nhóm giao diện (UI, con trỏ, dashboard) và hiệu ứng neon |
| **Paper-collage / journal** (giấy kem, chữ viết tay) | paper-title-card, marker-underline-title, riso-print-hits (vốn là mực in trên giấy), print-texture-transitions, draw-svg-trace, typewriter-moves, stroke-segment-build | Neon, glass, 3D bay lượn |
| **Quạ HD / viet-video-style** (hook 3 giây, quy tắc 7 giây) | Hook: trailer-grammar-moves, crash-zoom-punch, beat-cut-moves, slam-entrance-moves, flying-words, glitch-cycle. Thân video: cứ khoảng 7 giây xen một thẻ nhóm nhịp (rhythm) hoặc chuyển cảnh | Nhiều thẻ năng lượng cao liền nhau, vì sẽ hết chỗ để leo thang |
| **Hướng dẫn phần mềm / công cụ AI** | Nhóm interaction, ui-entrance, camera: cursor-flyover, type-and-filter, terminal-3d, scanline-annotate-focus, product-card-progressive-assemble | — |

**Xem video mẫu của từng thẻ:** gallery trực tuyến https://vincentwei1021.github.io/video-shotcraft/ (có lọc theo nhóm). Bản clone trên máy không kèm video, nên `gallery/library.html` mở ra sẽ không có hình nếu chưa chạy `gallery/fetch-media.sh`.

## 5. Gợi ý thứ tự đưa thêm vào style-library

Nên làm từng thẻ một, mỗi thẻ đi qua đủ hợp đồng card trong `style-library/GUIDE.md` (lint sạch, có preview MP4 và poster):

1. **Chữ nền tảng cho Reels:** blur-slide, marker-underline-title, paper-title-card, pill-slot-cycle. Đây là thẻ năng lượng thấp và trung bình, dùng được ở hầu hết video.
2. **Nhấn mạnh và nhịp:** crash-zoom-punch, rhythm-interrupt-moves (punch-in), speed-ramp-freeze, draw-svg-trace (khoanh chú thích).
3. **Chuyển cảnh:** transition-hidden-cut, shot-transitions (whip-pan), bottom-push-stack-wipe.
4. **Hook 3 giây đầu:** trailer-grammar-moves, stroke-segment-build. Hai thẻ này hợp quy tắc High-Pitch Hook 3 giây của `viet-video-style`.
