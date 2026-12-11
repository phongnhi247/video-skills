# Thư Viện Tổng Hợp Các Phong Cách Video (`phong-cach-video`)

Thư mục này tập hợp đầy đủ thông tin nhận diện, hình ảnh minh họa thực tế, bảng mã màu chuẩn (HEX/RGB) và font chữ của **4 phong cách video chính** đang có trong hệ thống `herk-edit-kit`.

---

## 🧭 Danh Mục 4 Phong Cách Video

| STT | Tên phong cách | Tông màu chủ đạo | Bộ Font chữ đặc trưng | Lĩnh vực phù hợp nhất | Thư mục chi tiết |
|:---:|---|---|---|---|:---:|
| **01** | **Kallaway Style** *(Dark Tech Creator)* | Nền tối đen ánh xanh (`#0B0F19`), neon cyan (`#37BDF8`), cam (`#F09025`) | `Montserrat ExtraBold` + `Fraunces 900 Italic` + `Roboto Mono` | Công nghệ, AI, Khởi nghiệp, SaaS, Lập trình | [Xem chi tiết](./01-kallaway-tech-creator/) |
| **02** | **Vox Explainer / Journal** *(Tạp chí tri thức)* | Giấy ấm (`#F6F2E9`), mực in (`#17130E`), bút dạ đỏ (`#E23B2E`) | `Fraunces 900 Italic` + `Playpen Sans` (viết tay) + `Archivo` | Tâm lý học, Bẫy tư duy, Tài chính, Storytelling, Phóng sự | [Xem chi tiết](./02-vox-journal-explainer/) |
| **03** | **Natural Clean Ver 2** *(Gần gũi & Chân thật)* | 100% bối cảnh phòng quay thật, thẻ kính mờ `Glassmorphism` | `Montserrat ExtraBold` + Subtitle ASS tô màu từ khóa | Tư vấn, Coaching, Podcast, Vlog đời sống, Khóa học | [Xem chi tiết](./03-natural-clean-ver2/) |
| **04** | **Nguyễn Đức Việt Style** *(Visual Flow & Authentic)* | Nền tối Obsidian (`#0E131F`), Trắng kem (`#F4F0E8`), Đỏ cardinal (`#E11D48`), Cây xanh (`#2E7D32`) | `Montserrat ExtraBold` (Hoa) + `Fraunces 900 Italic` (Nghiêng) | Đóng gói kỹ năng thật, Tư duy thị giác, Chuyên gia & Creator | [Xem chi tiết](./04-viet-duc-creative-hooks/) |

---

## 🎨 Cách Lựa Chọn Phong Cách Phù Hợp Cho Kênh Của Bạn

```mermaid
flowchart TD
    Q1{"Chủ đề video chính của bạn là gì?"}
    
    Q1 -->|Công nghệ / AI / Phần mềm / Khởi nghiệp| C1["Chọn 01 · Kallaway Style<br/>(Nền tối hiện đại, thẻ kính mờ, neon cyan)"]
    Q1 -->|Tâm lý học / Bài học cuộc sống / Phân tích sâu| C2["Chọn 02 · Vox / Journal Style<br/>(Nền giấy ấm, khung ảnh Polaroid, gạch bút dạ)"]
    Q1 -->|Tâm sự / Coaching / Muốn giữ góc phòng quay thật| C3["Chọn 03 · Natural Clean Ver 2<br/>(Không tách nền giả tạo, thẻ kính bay tinh tế)"]
    Q1 -->|Chuyên gia / Đóng gói kỹ năng thật / Tư duy thị giác| C4["Chọn 04 · Nguyễn Đức Việt Style<br/>(Typography chuẩn tạp chí, dòng chảy điểm neo, B-roll đa tầng)"]
```

---

## 📂 Cấu Trúc File Trong Thư Mục Này

```text
phong-cach-video/
├── README.md                      <-- Tài liệu tổng quan này
├── index.html                     <-- Trang Web Showcase tương tác (Mở bằng trình duyệt để xem demo sống động)
├── 01-kallaway-tech-creator/
│   ├── demo-kallaway.png          <-- Ảnh chụp frame thật minh họa phong cách
│   └── README.md                  <-- Bảng màu hex, font chữ và link xem 300 mẫu card động
├── 02-vox-journal-explainer/
│   ├── demo-journal-vox.png       <-- Ảnh chụp frame thật phong cách sổ tay tạp chí
│   └── README.md                  <-- Bảng màu giấy ấm, bút dạ và link xem 106 mẫu card động
├── 03-natural-clean-ver2/
│   ├── demo-natural-ver2.png      <-- Ảnh chụp frame giữ nguyên bối cảnh thật
│   └── README.md                  <-- Bảng màu, nguyên lý và script render mẫu
└── 04-viet-duc-creative-hooks/
    ├── demo-viet-duc.png          <-- Ảnh minh họa phong cách cắt tàng hình
    └── README.md                  <-- 5 trụ cột nhận diện và hướng dẫn quay 2 góc máy
```

---

## 🚀 Cách Yêu Cầu AI Dựng Theo Phong Cách Mong Muốn

Khi gửi video mới trong `input/<ten-video>`, bạn chỉ cần nói rõ phong cách mong muốn:
- *"Dựng video theo phong cách **Kallaway**"*
- *"Dựng video theo phong cách **Vox Journal**"*
- *"Dựng video theo phong cách **Natural Clean**"*
- *"Dựng video theo phong cách **Nguyễn Đức Việt**"*

Hệ thống sẽ tự động nạp bảng màu, font chữ và các mẫu card tương ứng để tạo video thành phẩm chuẩn xác!
