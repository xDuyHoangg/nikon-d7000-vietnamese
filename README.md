# Nikon D7000 Firmware v1.05 — Tiếng Việt (Vietnamese Firmware & Toolkit)

Bộ công cụ giải mã, tạo font bitmap tiếng Việt 36px, dịch thuật toàn bộ 2.880 chuỗi giao diện, đóng gói chống brick (`CRC-16/CCITT` + kiểm toán diff trắng) và quy trình nạp 3 bước an toàn cho máy ảnh **Nikon D7000 (Firmware A 1.04 / B 1.05)** cùng dữ liệu méo ống kính **NKLD v2.18 (`NKLD0218.BIN`)**.

---

## Hình ảnh hiển thị thực tế (Rendered từ `b750105a_vi_safe.bin`)

### Giao diện Menu & Hộp thoại Tiếng Việt
![Menu Preview](D7000Update/vietnamese/menu_preview.png)

### Bảng 134 Glyph Font Tiếng Việt 36px (Page `0x02` & Page `0x03`)
![Font Preview](D7000Update/vietnamese/font_preview.png)

---

## 1. Các bản Firmware đã đóng gói (`D7000Update/vietnamese/`)

Tất cả các gói `.bin` đều giữ **100% nguyên bản `a750010400.bin` (786.432 byte, CRC16 `0x0b95`)** và có kích thước chuẩn **`9,437,314` byte**:

| Phiên bản | Đường dẫn file | SHA-256 | Mô tả |
| :--- | :--- | :--- | :--- |
| **STOCK (Zin)** | `D7000Update/D7000_0105.bin` | `a100e3299c8679bdbd04be97a5dfbe73cfcecc8a84eb131b7fb677552fd7c831` | Firmware Nikon D7000 A 1.04 / B 1.05 nguyên gốc từ Nikon |
| **VI_CANARY** | `D7000Update/vietnamese/D7000_0105_VI_CANARY.bin` | `91997e87838c4c1a258b2b03ef01dce4cdde42f08215fc170eaa20fa13cc41f6` | Bản kiểm thử trung gian: chỉ nạp font tiếng Việt tại `0x781000..0x78A01C` + đổi nhãn `Indonesia` -> `Việt Nam` (giữ nguyên 100% bảng chuỗi Lang 20 gốc) |
| **VI_SAFE** | `D7000Update/vietnamese/D7000_0105_VI_SAFE.bin` | `c9ea7a8398563ddc21263fccf3e351793236950a47f15352d24b8ed1965ff0a6` | Bản tiếng Việt thuần: 134 ký tự tiếng Việt có dấu + toàn bộ 2.880 chuỗi giao diện tiếng Việt đóng gói **100% in-place**, không can thiệp mã máy |
| **VI_MOD** | `D7000Update/vietnamese/D7000_0105_VI_MOD.bin` | `26c8abfa23a844912591431af990dc519a865222e068f1aea769a822d0251061` | Bản tiếng Việt đầy đủ (`VI_SAFE`) kèm **5 bản vá NikonPatch** đã kiểm chứng từng byte trên kiến trúc Fujitsu FR80 |

### 5 tính năng mở rộng trong bản `VI_MOD`
1. **Unlimited Video Recording** (`0x741FE`, `0x74D28`): Gỡ giới hạn thời lượng quay video 20 phút.
2. **1080p24 Higher Bitrate** (`0x73B84`, `0x73B98`): Nâng bitrate quay 1080p24 lên **HQ 36 Mbps / NQ 22 Mbps**.
3. **Disable Nikon Star Eater** (`0xC882A`, `0xC8A96`): Tắt bộ lọc khử nhiễu không gian RAW làm mất sao nhỏ khi chụp thiên văn.
4. **LiveView No Display Auto Off** (`0x195F2A`, `0x198A10`, `0x198D18`): Không tự tắt màn hình hiển thị khi dùng LiveView / HDMI.
5. **HDMI Output 720p FullScreen** (`0x1E7888`, `0x1E7894`): Xuất tín hiệu HDMI 720p toàn khung hình (1280×720).

---

## 2. Kiến trúc Kỹ thuật & Cơ chế Chống Brick

### Giải mã container Nikon EXPEED & NKLD (`unpack_nikon.py`)
- **Firmware Container (`D7000_0105.bin`)**: Giải mã/mã hóa đối xứng bằng lịch XOR 3 tầng chuẩn EXPEED (`XOR_ORD1`, `XOR_ORD2`, `XOR_ORD3` với `XOR_ORD3[0x0A] == 0x00`). Kiểm chứng `CRC-16/CCITT` (`poly=0x1021`) cho từng phân vùng con (`init=0x0000`) và toàn gói (`init=0xCD18`, kết quả `0xb2ff`).
- **Distortion Control (`DCDATAUpdate/NKLD0218.BIN`)**: Giải mã luồng khóa `NkldUtils` (`IV=0xB401C81B`, `key="NCDSLR"`) và tách toàn bộ **307 cấu hình ống kính** ra `DCDATAUpdate/unpacked/entries/`.

### Font Bitmap Tiếng Việt 36px (`vietnamese_font.py`)
- Tận dụng **26 ký tự** đã có sẵn trong Page `0x02` và vẽ mới **108 glyph tiếng Việt** (đầy đủ dấu thanh, mũ, trăng, râu `ơ/ư`, gạch ngang `đ/Đ` hoa & thường) khớp hoàn toàn với độ cao `36px` và độ dày nét của Nikon D7000.
- Mở rộng:
  - **Page `0x02` (Latin Extended)**: `81` -> `128` glyph (`0xD1..0xFF`: 47 ký tự mới).
  - **Page `0x03` (Cyrillic)**: `62` -> `123` glyph (`0xBE..0xFA`: 61 ký tự mới), giữ nguyên 62 ký tự Cyrillic gốc ở đầu bảng.
- Dữ liệu bitmap, bảng offset 16-bit và bảng độ rộng (`width`) được cấp phát gọn trong vùng NOR Flash trống `0xFF` tại **`0x781000..0x78A01C`** (`36,892` byte, nằm gọn trong cửa sổ cho phép `0x781000..0x78F000`).

### Đóng gói ngôn ngữ Tiếng Việt 100% In-Place (`extract_strings.py`, `make_translations.py`, `patch_vietnamese.py`)
- Thay thế slot **Language 20 (`Indonesia` -> `Việt Nam`)**:
  - Bảng con trỏ (`2,884` pointer 32-bit big-endian tại `0x6A6114..0x6A8E24`).
  - Vùng chuỗi (`Seg 3 -> Seg 2 -> Seg 1 -> Seg 0`) được đóng gói **100% tại chỗ (in-place)** trong đúng vùng nhớ gốc `0x6A8E24..0x6BC89A`: sử dụng **`73,773 / 80,502` byte** (còn dư `6,729` byte, không dịch chuyển bất kỳ vùng nhớ nào khác).
- Nhãn tên ngôn ngữ `Indonesia` (9 byte) trong 21 ngôn ngữ còn lại được thay đúng 9 byte in-place bằng `Việt Nam` (`56 69 E3 02 74 20 4E 61 6D`) mà không làm lệch bất kỳ con trỏ nào.
- Bộ kiểm toán `verify_firmware_integrity()` kiểm tra từng byte giữa bản gốc và bản vá, chặn đứng mọi thay đổi ngoài danh sách vùng nhớ cho phép (whitelist), kiểm tra biên offset 16-bit của mọi glyph và tự động tính lại `line_count` cho các hộp thoại nhiều dòng (`Seg 0`, `Seg 1`, `Seg 2`).

---

## 3. Quy trình Nạp 3 Bước An Toàn & Khôi Phục Về Bản Zin

Xem chi tiết hướng dẫn đầy đủ tại: **[`D7000Update/vietnamese/ROLLBACK_GUIDE_VI.md`](D7000Update/vietnamese/ROLLBACK_GUIDE_VI.md)**.

### Bước 0: Kiểm tra & khóa bản backup zin
```powershell
python recovery_helper.py backup
```

### Bước 1: Nạp bản `VI_CANARY` (kiểm tra đọc font `0x781000` trên máy thật)
1. Để ngôn ngữ máy ảnh ở **`English`**.
2. Chép bản Canary lên thẻ SD đã format trên D7000 (thay `E:\` bằng ký tự ổ đĩa thẻ SD):
   ```powershell
   python recovery_helper.py stage canary E:\
   python recovery_helper.py verify-sd E:\
   ```
3. Cắm thẻ vào **Slot 1**, vào `SETUP MENU` -> `Firmware version` -> `Update` -> `Yes`.
4. Sau khi máy khởi động lại bằng tiếng Anh, vào `SETUP MENU` -> `Language(LANG)` kiểm tra mục **`Việt Nam`** hiển thị rõ nét, đúng dấu `ệ`.

### Bước 2: Nạp bản `VI_SAFE` (tiếng Việt đầy đủ)
```powershell
python recovery_helper.py stage safe E:\
python recovery_helper.py verify-sd E:\
```
Sau khi nạp xong, vào `SETUP MENU` -> `Language(LANG)` -> chọn **`Việt Nam`**.

### Bước 3 (Tùy chọn): Nạp bản `VI_MOD` (tiếng Việt + 5 mod NikonPatch)
```powershell
python recovery_helper.py stage mod E:\
python recovery_helper.py verify-sd E:\
```

### Khôi phục về bản Zin (`STOCK`) bất kỳ lúc nào
```powershell
python recovery_helper.py stage stock E:\
python recovery_helper.py verify-sd E:\
```
D7000 cho phép flash đè bản `1.05` zin lên bản `1.05` mod. Nếu cần thao tác "bấm phím mù" khi không nhìn rõ chữ, làm theo mục 3 trong [`ROLLBACK_GUIDE_VI.md`](D7000Update/vietnamese/ROLLBACK_GUIDE_VI.md).

---

## 4. Tự Build Lại Từ Mã Nguồn

Yêu cầu: **Python 3.10+** và thư viện **`Pillow`** (`pip install pillow`).

```powershell
# 1. Giải mã & tách gói firmware gốc D7000_0105.bin + dữ liệu ống kính NKLD0218.BIN
python unpack_nikon.py

# 2. Trích xuất 2.880 chuỗi tiếng Anh kèm kiểm chứng round-trip 100% lossless
python extract_strings.py

# 3. Tạo & kiểm tra bảng dịch tiếng Việt (translations_vi.json)
python make_translations.py

# 4. Đóng gói & kiểm chứng VI_CANARY, VI_SAFE, VI_MOD + xuất ảnh preview
python patch_vietnamese.py

# 5. Kiểm tra CRC16 / SHA-256 toàn bộ các bản build và cập nhật SHA256SUMS.txt
python recovery_helper.py backup
```

---

## 5. Cấu trúc Thư mục

```text
├── unpack_nikon.py              # Giải mã / tách gói firmware EXPEED (.bin) & NKLD (.BIN)
├── vietnamese_font.py           # Sinh 108 glyph tiếng Việt 36px & vá bảng font Page 2/3
├── extract_strings.py           # Trích xuất & tokenize lossless 2.880 chuỗi từ b750105a.bin
├── make_translations.py         # Từ điển dịch thuật tiếng Việt & kiểm tra mã hóa
├── patch_vietnamese.py          # Build VI_CANARY, VI_SAFE, VI_MOD + kiểm toán chống brick
├── recovery_helper.py           # CLI khóa backup zin, chép thẻ SD & kiểm chứng CRC16/SHA-256
├── D7000Update/
│   ├── D7000_0105.bin           # Firmware Nikon D7000 v1.05 gốc (STOCK)
│   ├── unpacked/                # a750010400.bin (A 1.04) & b750105a.bin (B 1.05) đã giải mã
│   └── vietnamese/
│       ├── D7000_0105_VI_CANARY.bin
│       ├── D7000_0105_VI_SAFE.bin
│       ├── D7000_0105_VI_MOD.bin
│       ├── ROLLBACK_GUIDE_VI.md # Hướng dẫn nạp 3 bước & khôi phục về bản zin
│       ├── font_preview.png     # Ảnh chụp bảng 134 ký tự tiếng Việt 36px
│       ├── menu_preview.png     # Ảnh mô phỏng menu & hộp thoại tiếng Việt
│       ├── extracted_en.json    # Dữ liệu 2.880 slot chuỗi tiếng Anh
│       ├── translations_vi.json # Bản ánh xạ dịch thuật Anh -> Việt
│       └── recovery_stock/
│           ├── D7000_0105.bin   # Bản sao firmware zin đã khóa kiểm chứng
│           └── SHA256SUMS.txt   # Bảng mã băm SHA-256 & CRC16 của cả 4 bản
└── DCDATAUpdate/
    ├── NKLD0218.BIN             # Gói dữ liệu méo ống kính Nikon v2.18 gốc
    └── unpacked/                # Payload đã giải mã & 307 file cấu hình ống kính
```
