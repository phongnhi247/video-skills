# Sổ Tay Kỹ Thuật Dựng Chuyển Cảnh & Thiết Lập Góc Quay
## (Tư Duy Dòng Chảy & 4 Kiểu Chuyển Cảnh CapCut Thuần Túy)

Tài liệu hướng dẫn kỹ thuật bóc tách từ các video viral của kênh Nguyễn Đức Việt:
> *"Bây giờ công cụ CapCut chỉ cần học trong 1 ngày, nhưng Tư Duy Thị Giác thì phải nghĩ về nó. Thay vì đặt máy quay bừa bãi rồi về phòng dựng cố 'cứu', hãy tính toán trước Dòng Chảy (Flow)."*

---

## 1. Bốn Kiểu Chuyển Cảnh Thực Chiến Trong CapCut (Không Cần Plugin)

Tuyệt đối không lạm dụng các hiệu ứng chuyển cảnh lòe loẹt có sẵn trong CapCut (như xoay lốc xoáy, nứt gương, chớp nháy màu mè). Thay vào đó, áp dụng 4 kỹ thuật chuyển cảnh điện ảnh:

### Kiểu 1: Cắt Trên Hành Động (Cut On Action)
- **Cơ chế:** Cắt đúng khoảnh khắc nhân vật đang thực hiện một cử động dứt khoát:
  - Tay đang vung qua ống kính (Whip hand).
  - Đầu đang nghiêng/gật hoặc người đang ngồi xuống ghế.
  - Chân đang bước đi hoặc thân người xoay nhẹ.
- **Thực hiện trong CapCut:**
  - Clip 1: Đặt điểm Out ngay khi bàn tay bắt đầu chuyển động nhanh che 30% - 50% khung hình.
  - Clip 2: Đặt điểm In ở tư thế tay tiếp tục hoàn tất chuyển động đó ở bối cảnh mới.
  - Kết quả: Não người xem bị cuốn theo quán tính của bàn tay và tự động bỏ qua vết cắt không gian.

### Kiểu 2: Match Cut Bằng Điểm Neo (Anchor Object Match Cut)
- **Cơ chế:** Lấy một vật thể có hình dáng hoặc chuyển động tương đồng làm điểm neo thị giác giữa 2 cảnh quay hoàn toàn khác nhau.
- **Ví dụ từ kênh Nguyễn Đức Việt:**
  - *Cảnh 1 (Sân thượng ngoài trời):* Cầm quả bóng tennis/pickleball và ném sang góc phải khung hình.
  - *Cảnh 2 (Trong phòng làm việc):* Quả bóng rơi xuống bàn cắt (cutting mat) và tay chụp lấy.
  - Khi xem, mắt khán giả dính chặt vào quả bóng đang di chuyển và chuyển mượt mà từ không gian ngoài trời vào phòng thu trong 1/24 giây.
- **Các vật thể neo thông dụng khác:**
  - Cốc cà phê / ly nước (nhấc lên ở cảnh A $\rightarrow$ đặt xuống ở cảnh B).
  - Chiếc bút / ngón tay chỉ vào camera.
  - Điện thoại di động (giơ lên chụp $\rightarrow$ chuyển vào màn hình).

### Kiểu 3: Whip Pan / Motion Blur Tự Thân
- **Cơ chế:** Dùng chính tốc độ lia máy của tay hoặc sự che chắn của cơ thể để tạo độ nhòe chuyển động (Motion Blur) tự nhiên.
- **Thực hiện:**
  - Đưa nắm đấm hoặc lòng bàn tay che sát ống kính camera ở cuối câu 1.
  - Kéo tay ra khỏi ống kính ở đầu câu 2 tại một bối cảnh khác.
  - Vết cắt nằm ngay frame tối nhất/nhòe nhất khi tay che kín cảm biến. Không cần thêm bất kỳ transition kỹ thuật số nào.

### Kiểu 4: Nhịp Thở Phóng To & Thu Nhỏ Mượt (Smooth Ease Zoom-In / Zoom-Out & Punch-In)
- **Quy tắc vàng:** Không bao giờ để khung hình người nói đứng yên ở `1.00x` suốt cả video. Một góc máy tĩnh 100% khiến người xem có cảm giác video bị "đơ" và thiếu năng lượng hội thoại.
- **2 Cơ chế Phóng/Thu kết hợp (Chuẩn Nguyễn Đức Việt & Quạ HD):**
  1. **Smooth Ease-In-Out Zoom (Zoom Ra / Zoom Vào Mượt theo đường cong Bezier `cubic-bezier(0.25, 1, 0.5, 1)` trong `0.35s – 0.6s`):**
     - **Zoom Vào (`1.00x` $\rightarrow$ `1.16x - 1.22x`):** Dùng khi bắt đầu xoáy sâu vào nỗi đau (*"thấy hơi phèn đúng không?"*), bật mí bí mật (*"Ê, ít ai nói mới đúng"*), hoặc nhấn công thức đắt giá (*"7 GIÂY"*, *"ĐỪNG LẠM DỤNG"*, *"NGHE BẮT TAI LÀ ĐƯỢC"*).
     - **Zoom Ra (`1.18x` $\rightarrow$ `1.00x`):** Dùng ngay khi giải phóng căng thẳng, chuyển từ câu hỏi sang phần giải thích rộng mở, hoặc khi bật thẻ đồ họa/ảnh minh họa lên trước ngực (thu nhẹ người về `1.00x` để nhường không gian cho đồ họa).
     - **Slow Creep / Push-in (`1.00x` $\rightarrow$ `1.08x` trong `2.5s – 4.0s`):** Khi người nói đang lập luận một câu dài liên tục, khung hình trượt vào cực nhẹ tạo lực hút vô hình.
  2. **Hard Punch-In Cut (`1.00x` $\rightarrow$ `1.15x` tức thì ngay tại vết cắt):**
     - Dùng để giấu vết cắt khoảng lặng (Jump-cut) hoặc khi chuyển câu dứt khoát.
- **Lưu ý căn chỉnh:** Điểm neo phóng to (Anchor Point) luôn khóa tại **vị trí giữa 2 mắt / sống mũi của nhân vật** (`y ≈ 35% - 42%` chiều cao khung hình) để khi zoom vào đầu nhân vật không bị đội nóc khung hình 9:16.
---

## 2. Hệ Thống 4 Bối Cảnh Quay Thực Tế Chuẩn Phong Cách

Thay vì ngồi một chỗ trong góc phòng đơn điệu, phong cách Nguyễn Đức Việt phân bổ linh hoạt theo 4 bối cảnh mang lại cảm giác chân thật và uy tín:

```
┌────────────────────────────────────────────────────────────────────────┐
│                        4 BỐI CẢNH QUAY THỰC CHIẾN                      │
├──────────────────────────┬─────────────────────────────────────────────┤
│ 1. STUDIO CÂY XANH       │ - Áo blazer đen + phông xám, mic Rode       │
│    (Chuyên gia đàm đạo)  │ - Nền tối, cây trầu bà monstera / calathea │
│                          │ - Ánh sáng mềm dịu, trò chuyện tiếp khách   │
├──────────────────────────┼─────────────────────────────────────────────┤
│ 2. ROOFTOP SÂN THƯỢNG    │ - Áo gió thể thao, không gian mở Hà Nội     │
│    (Tư duy & Đột phá)    │ - Ánh sáng tự nhiên, góc nhìn bao quát      │
│                          │ - Phù hợp kịch bản bẻ gãy niềm tin cũ       │
├──────────────────────────┼─────────────────────────────────────────────┤
│ 3. BÀN LÀM VIỆC MACBOOK  │ - Sơ mi cổ tàu navy, tủ gỗ ấm cúng          │
│    (Thực hành & Kỹ năng) │ - Macro bàn phím gõ chữ, màn hình laptop   │
│                          │ - Góc máy thấp (Low-angle) nhìn lên mặt     │
├──────────────────────────┼─────────────────────────────────────────────┤
│ 4. CÔNG VIÊN / NGOÀI TRỜI│ - Trang phục thể thao năng động (Li-Ning)   │
│    (Hành động & Năng lượng│ - Vừa đi bộ vừa nói dứt khoát, tay vung     │
│                          │ - Phù hợp các video mẹo ngắn 60s, kỹ thuật  │
└──────────────────────────┴─────────────────────────────────────────────┘
```

---

## 3. Kỹ Thuật Đan Xen B-Roll Đa Tầng

Một video 60-90s chuẩn phong cách Nguyễn Đức Việt không bao giờ chỉ có "đầu người nói từ đầu đến cuối". B-roll được chèn vào đúng các điểm rơi cảm xúc:

1. **Macro Insert (Cận cảnh tinh tế):**
   - *Điểm rơi:* Khi nói đến sự tập trung, viết lách, đóng gói kỹ năng.
   - *Hình ảnh:* Cận cảnh ngón tay gõ phím cơ/MacBook, cận cảnh con trỏ chuột nhấp nháy trên nền text, cận cảnh bàn tay xoay quả bóng.
2. **Nature Insert (Khoảng nghỉ sinh thái):**
   - *Điểm rơi:* Khi nói về "tần số", "kỷ nguyên mới", "thư thái tiếp khách".
   - *Hình ảnh:* Cận cảnh những phiến lá cây đuôi công xanh mướt đung đưa nhẹ, mang lại cảm giác dịu mắt cho người xem sau những câu nói dồn dập.
3. **Documentary Footage (Thước phim thực chiến):**
   - *Điểm rơi:* Khi nhắc đến "15 năm đứng lớp", "hướng dẫn anh em học viên".
   - *Hình ảnh:* Thước phim tư liệu hậu trường quay cảnh anh Việt đang trực tiếp chỉ việc cho học viên bên bàn laptop, thêm hiệu ứng film burn/light leak ấm áp.
