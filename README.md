<div align="center">

# 📸 Nikon D7000 Firmware v1.05 — Tiếng Việt & Reverse Engineering Toolkit

**Bộ Công Cụ Việt Hóa Firmware Nikon D7000 (A 1.04 / B 1.05), Trình Tạo Font Bitmap 36px & Kiểm Toán Chống Brick**  
*Complete Vietnamese Localization, 36px Bitmap Font Engine, FR80 Binary Patcher & Anti-Brick Verification Suite for Nikon D7000*

[![Author](https://img.shields.io/badge/Developed%20%26%20Distributed%20by-xDuyHoangg-0A66C2?style=for-the-badge&logo=github)](https://github.com/xDuyHoangg)
[![Target](https://img.shields.io/badge/Camera-Nikon%20D7000%20v1.05-F5C518?style=for-the-badge)](https://github.com/xDuyHoangg/nikon-d7000-vietnamese)
[![Architecture](https://img.shields.io/badge/MCU%20%2F%20DSP-Fujitsu%20FR80%20(EXPEED%202)-8A2BE2?style=for-the-badge)](https://github.com/xDuyHoangg/nikon-d7000-vietnamese)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![CRC16](https://img.shields.io/badge/Package%20CRC16-0xB2FF%20Verified-2EA043?style=for-the-badge)](D7000Update/vietnamese/recovery_stock/SHA256SUMS.txt)

---

**[🇻🇳 Tiếng Việt](#-tiếng-việt-vietnamese-documentation)** • **[🇬🇧 English](#-english-documentation)** • **[📦 Tải Firmware / Downloads](#1-các-bản-firmware-phát-hành-firmware-builds)** • **[🛡️ Hướng Dẫn Nạp & Cứu Brick / Safe Flashing & Rollback](D7000Update/vietnamese/ROLLBACK_GUIDE_VI.md)**

**Phát triển & Phân phối bởi / Developed & Distributed by: [@xDuyHoangg](https://github.com/xDuyHoangg)**

</div>

---

## 🖼️ Giao Diện Thực Tế / Live Firmware Previews

> Hình ảnh dưới đây được kết xuất trực tiếp từng pixel từ binary đã vá `b750105a_vi_safe.bin` bằng chính bảng descriptor font (`0x34E54C`) và bảng chuỗi (`0x6A6114`) của firmware Nikon D7000.  
> *Rendered pixel-accurately from the patched `b750105a_vi_safe.bin` binary using the firmware's own font descriptor tables (`0x34E54C`) and string pointer tables (`0x6A6114`).*

### Giao Diện Menu & Hộp Thoại Tiếng Việt / Vietnamese Menus & Dialogs
![Menu Preview](D7000Update/vietnamese/menu_preview.png)

### Bảng 134 Glyph Font Tiếng Việt 36px / 134 Vietnamese 36px Bitmap Glyphs (Page `0x02` & Page `0x03`)
![Font Preview](D7000Update/vietnamese/font_preview.png)

---

# 🇻🇳 Tiếng Việt (Vietnamese Documentation)

## Giới thiệu dự án

Dự án này được nghiên cứu, dịch ngược (reverse-engineered), phát triển và phân phối bởi **[xDuyHoangg](https://github.com/xDuyHoangg)** nhằm mang giao diện **Tiếng Việt có dấu đầy đủ** lên máy ảnh DSLR **Nikon D7000 (Firmware A 1.04 / B 1.05)** với tiêu chuẩn an toàn phần cứng cao nhất:

- **Giữ nguyên 100% Bootloader/Sub-CPU (`a750010400.bin`)**: Tuyệt đối không chạm vào phân vùng `A` (`786,432` byte, `CRC16 = 0x0b95`) để trình nạp firmware của máy luôn an toàn.
- **Font Bitmap 36px Tiếng Việt sắc nét**: Tận dụng 26 ký tự có sẵn trong Page `0x02` và thiết kế mới **108 glyph tiếng Việt** (đầy đủ 6 thanh điệu, dấu mũ `â/ê/ô`, dấu trăng `ă`, dấu râu `ơ/ư` và `đ/Đ` hoa/thường) đặt trong vùng NOR Flash trống `0x781000..0x78A01C`.
- **Đóng gói 2.880 chuỗi ngôn ngữ 100% In-Place**: Toàn bộ `2,880` chuỗi giao diện của slot **Language 20 (`Indonesia` → `Việt Nam`)** được nén và ghi đè vừa khít vào đúng vùng nhớ gốc `0x6A8E24..0x6BC89A` (`73,773 / 80,502` byte, còn dư `6,729` byte), không dịch chuyển bất kỳ hàm hay dữ liệu nào của hệ thống.
- **Kiểm toán chống brick tự động (Strict Whitelist Diff Audit)**: Trình đóng gói kiểm tra đối chiếu từng byte trên toàn bộ `8,650,750` byte của `b750105a.bin`, từ chối đóng gói nếu có dù chỉ 1 byte thay đổi ngoài danh sách vùng nhớ được cấp phép.

---

## 1. Các bản Firmware phát hành (Firmware Builds)

Tất cả các bản build nằm tại thư mục [`D7000Update/vietnamese/`](D7000Update/vietnamese/), đều có kích thước chuẩn **`9,437,314` byte** và vượt qua kiểm tra `CRC-16/CCITT` (`0xb2ff`):

| Mã bản build | Đường dẫn file | SHA-256 Checksum | Mục đích sử dụng |
| :--- | :--- | :--- | :--- |
| **`STOCK`** | [`D7000Update/D7000_0105.bin`](D7000Update/D7000_0105.bin) | `a100e3299c8679bdbd04be97a5dfbe73cfcecc8a84eb131b7fb677552fd7c831` | Firmware Nikon D7000 A 1.04 / B 1.05 nguyên bản chính hãng để đối chiếu & khôi phục về zin. |
| **`VI_CANARY`** | [`D7000Update/vietnamese/D7000_0105_VI_CANARY.bin`](D7000Update/vietnamese/D7000_0105_VI_CANARY.bin) | `91997e87838c4c1a258b2b03ef01dce4cdde42f08215fc170eaa20fa13cc41f6` | **Bước nạp kiểm thử 1**: Chỉ thêm font tiếng Việt tại `0x781000` + đổi nhãn `Indonesia` → `Việt Nam` (giữ nguyên 100% bảng chuỗi Lang 20 gốc). |
| **`VI_SAFE`** | [`D7000Update/vietnamese/D7000_0105_VI_SAFE.bin`](D7000Update/vietnamese/D7000_0105_VI_SAFE.bin) | `c9ea7a8398563ddc21263fccf3e351793236950a47f15352d24b8ed1965ff0a6` | **Bản Tiếng Việt Thuần (Khuyên dùng)**: Đầy đủ font 36px + 2.880 chuỗi Tiếng Việt in-place, không can thiệp bất kỳ lệnh mã máy nào. |
| **`VI_MOD`** | [`D7000Update/vietnamese/D7000_0105_VI_MOD.bin`](D7000Update/vietnamese/D7000_0105_VI_MOD.bin) | `26c8abfa23a844912591431af990dc519a865222e068f1aea769a822d0251061` | **Bản Tiếng Việt + 5 Mod NikonPatch**: Bao gồm toàn bộ `VI_SAFE` kèm 5 bản vá tính năng mở rộng đã xác thực mã máy FR80. |

### Chi tiết 5 tính năng mở rộng trong bản `VI_MOD`

| # | Tính năng | File Offset (`b750105a.bin`) | Byte Gốc → Byte Vá | Tác dụng kỹ thuật |
| :-: | :--- | :--- | :--- | :--- |
| 1 | **Unlimited Video Recording** | `0x0741FE`<br>`0x074D28` | `E4 03` → `E0 03`<br>`E2 0B` → `E0 0B` | Gỡ bỏ giới hạn thời lượng quay phim 20 phút của Nikon. |
| 2 | **1080p24 Higher Video Bitrate** | `0x073B84`<br>`0x073B98` | `9F 81 01 4F B1 80...` → `9F 81 02 06 CC 80...`<br>`9F 81 00 B7 1B 00...` → `9F 81 01 4F B1 80...` | Nâng bitrate video 1080p24 lên **36 Mbps (HQ)** và **22 Mbps (NQ)**. |
| 3 | **Disable Nikon Star Eater** | `0x0C882A`<br>`0x0C8A96` | `ED 12` → `E0 12`<br>`ED 12` → `E0 12` | Tắt thuật toán lọc nhiễu không gian RAW làm mất sao nhỏ khi phơi sáng thiên văn. |
| 4 | **LiveView No Display Auto Off** | `0x195F2A`<br>`0x198A10`<br>`0x198D18` | `E2 16` → `E1 16`<br>`E2 0F` → `E1 0F`<br>`E3 14` → `E0 14` | Ngăn tự động tắt hiển thị khi dùng LiveView / xuất HDMI lâu (đã kiểm chứng preamble `9F 80 8F 84 C4 45 88 10`). |
| 5 | **HDMI Output 720p FullScreen** | `0x1E7888`<br>`0x1E7894` | `00 00 5A A4...` → `00 00 00 00...`<br>`05 00 02 80...` → `05 00 02 80 05 00 02 D0...` | Mở khung hình HDMI output lên toàn màn hình 720p (`1280×720`). |

---

## 2. Kiến trúc Kỹ thuật (Technical Architecture)

```mermaid
flowchart LR
    A["D7000_0105.bin<br/>(XOR 3-Layer Container)"] -->|unpack_nikon.py| B["a750010400.bin (Unmodified)<br/>b750105a.bin (Main OS 8.65MB)"]
    B -->|extract_strings.py| C["extracted_en.json<br/>(2,880 Tokenized Slots)"]
    C -->|make_translations.py| D["translations_vi.json<br/>(100% Encodable VI Map)"]
    B -->|vietnamese_font.py| E["Page 2 (128) & Page 3 (123)<br/>36px Glyphs @ 0x781000"]
    D --> F["patch_vietnamese.py<br/>In-Place Lang 20 + Whitelist Audit"]
    E --> F
    F --> G["VI_CANARY / VI_SAFE / VI_MOD<br/>+ CRC16 & SHA-256 Verification"]
```

1. **Giải mã Container EXPEED & Dữ liệu ống kính NKLD ([`unpack_nikon.py`](unpack_nikon.py))**:
   - Giải mã đối xứng 3 bảng hoán vị XOR 256-byte (`XOR_ORD1`, `XOR_ORD2`, `XOR_ORD3`), xác thực header 32-byte `91 87 3F 9A...`, tách `a750010400.bin` và `b750105a.bin`, kiểm tra `CRC-16/CCITT` của từng entry (`init=0x0000`) và toàn gói (`init=0xCD18`).
   - Hỗ trợ giải mã luôn file dữ liệu méo ống kính [`DCDATAUpdate/NKLD0218.BIN`](DCDATAUpdate/NKLD0218.BIN) (NKLD v2.18, magic `0x87C7CAAC`, keystream `NkldUtils` với `IV=0xB401C81B`, `key="NCDSLR"`) thành **307 hồ sơ ống kính** trong [`DCDATAUpdate/unpacked/entries/`](DCDATAUpdate/unpacked/entries/).
2. **Trình tạo Font Bitmap Tiếng Việt 36px ([`vietnamese_font.py`](vietnamese_font.py))**:
   - Firmware `b750105a.bin` được nạp tại địa chỉ ảo `BASE_VA = 0x40000`. Bảng descriptor font nằm tại `0x34E54C` (16 byte/page) và bảng con trỏ độ rộng (`width pointer table`) nằm tại `0x34F45C` (4 byte/page).
   - Giữ nguyên 81 glyph đầu của **Page `0x02`** và nối thêm 47 glyph tiếng Việt mới vào `0xD1..0xFF` (tổng 128 glyph).
   - Giữ nguyên 62 glyph Cyrillic đầu của **Page `0x03`** và nối thêm 61 glyph tiếng Việt mới vào `0xBE..0xFA` (tổng 123 glyph).
   - Toàn bộ bitmap, bảng offset 16-bit (`< 0x8000`) và bảng width mới được ghi vào vùng flash trống `0x781000..0x78A01C` (`36,892` byte).
3. **Tokenize Lossless & Đóng gói Chuỗi In-Place ([`extract_strings.py`](extract_strings.py), [`make_translations.py`](make_translations.py), [`patch_vietnamese.py`](patch_vietnamese.py))**:
   - Định vị toàn bộ 22 bảng ngôn ngữ (`2,884` con trỏ/ngôn ngữ = `2,880` chuỗi chia làm 4 phân đoạn `Seg 0`, `Seg 1`, `Seg 2`, `Seg 3`).
   - Bảo toàn tuyệt đối các mã điều khiển 2-byte (`0x0E xx`, `0x0F xx`), glyph đặc biệt của Nikon (`{G:xxxx}`) và tự động tính lại byte `line_count` đầu chuỗi cho các phân đoạn hộp thoại (`Seg 0`, `Seg 1`, `Seg 2`).

---

## 3. Quy trình Nạp 3 Bước An Toàn & Khôi Phục Về Bản Zin

> [!IMPORTANT]
> Chip NOR Flash của Nikon D7000 chỉ có **1 slot duy nhất** (không có phân vùng A/B song song). Luôn thực hiện đúng quy trình 3 bước bằng [`recovery_helper.py`](recovery_helper.py) và đọc kỹ **[`ROLLBACK_GUIDE_VI.md`](D7000Update/vietnamese/ROLLBACK_GUIDE_VI.md)** trước khi flash lên thân máy.

### Bước 0: Khóa bản backup zin & kiểm tra toàn vẹn
```powershell
python recovery_helper.py backup
```

### Bước 1: Nạp bản `VI_CANARY` (Kiểm tra đọc font `0x781000` trên thân máy thật)
1. Đặt ngôn ngữ trên máy D7000 về **`English`**.
2. Chép bản `VI_CANARY` vào thẻ SD đã format trên D7000 (thay `E:\` bằng ổ thẻ SD của bạn):
   ```powershell
   python recovery_helper.py stage canary E:\
   python recovery_helper.py verify-sd E:\
   ```
3. Cắm thẻ SD vào **Slot 1**, vào `SETUP MENU` → `Firmware version` → `Update` → `Yes`.
4. Khi máy báo hoàn tất và khởi động lại ở tiếng Anh, vào `SETUP MENU` → `Language(LANG)`: nếu thấy dòng **`Việt Nam`** hiển thị sắc nét (chữ `ệ` rõ dấu), máy đã đọc vùng font `0x781000` hoàn hảo.

### Bước 2: Nạp bản `VI_SAFE` (Tiếng Việt đầy đủ)
```powershell
python recovery_helper.py stage safe E:\
python recovery_helper.py verify-sd E:\
```
Sau khi nạp xong, vào `SETUP MENU` → `Language(LANG)` → chọn **`Việt Nam`** để chuyển toàn bộ hệ thống sang tiếng Việt.

### Bước 3 (Tùy chọn): Nạp bản `VI_MOD` (Tiếng Việt + 5 mod NikonPatch)
```powershell
python recovery_helper.py stage mod E:\
python recovery_helper.py verify-sd E:\
```

### Khôi phục về bản Zin (`STOCK`) bất kỳ lúc nào
```powershell
python recovery_helper.py stage stock E:\
python recovery_helper.py verify-sd E:\
```
Nikon D7000 cho phép flash đè bản `1.05` zin lên bản `1.05` đã mod. Trong trường hợp màn hình lỗi chữ, xem hướng dẫn **"Bấm phím mù" (Blind Rollback)** tại Mục 3 của [`ROLLBACK_GUIDE_VI.md`](D7000Update/vietnamese/ROLLBACK_GUIDE_VI.md).

---

## 4. Tự Build Lại Từ Mã Nguồn (Build From Source)

Yêu cầu: **Python 3.10+** và thư viện `Pillow` (`pip install pillow`).

```powershell
# 1. Giải mã & tách gói firmware gốc D7000_0105.bin + dữ liệu ống kính NKLD0218.BIN
python unpack_nikon.py

# 2. Trích xuất 2.880 chuỗi tiếng Anh kèm kiểm chứng round-trip 100% lossless
python extract_strings.py

# 3. Sinh & kiểm tra bảng dịch tiếng Việt (translations_vi.json)
python make_translations.py

# 4. Build VI_CANARY, VI_SAFE, VI_MOD + chạy kiểm toán chống brick + xuất ảnh preview
python patch_vietnamese.py

# 5. Kiểm tra CRC16 / SHA-256 toàn bộ các bản build và cập nhật SHA256SUMS.txt
python recovery_helper.py backup
```

---
---

# 🇬🇧 English Documentation

## Overview

Researched, reverse-engineered, developed, and distributed by **[xDuyHoangg](https://github.com/xDuyHoangg)**, this repository provides a complete, deterministic **Vietnamese localization and firmware modification toolkit** for the **Nikon D7000 DSLR (Firmware A 1.04 / B 1.05)**:

- **100% Untouched Sub-CPU / Bootloader (`a750010400.bin`)**: The `A` firmware image (`786,432` bytes, `CRC16 = 0x0b95`) is verified byte-for-byte identical to Nikon's stock binary in every build.
- **Proportional 36px Vietnamese Bitmap Font Engine**: Reuses 26 native diacritic glyphs in Page `0x02` and synthesizes **108 new 36px Vietnamese bitmap glyphs** matching Nikon's stroke geometry, allocated inside erased NOR Flash (`0x781000..0x78A01C`).
- **100% In-Place String Table Repacking**: Replaces **Language 20 (`Indonesia` → `Việt Nam`)** across all `2,880` UI string slots (`Seg 0`, `Seg 1`, `Seg 2`, `Seg 3`) strictly in-place at `0x6A8E24..0x6BC89A` (`73,773 / 80,502` bytes used; `6,729` bytes of safety headroom), shifting zero code or data addresses outside Language 20.
- **Strict Anti-Brick Whitelist Diff Auditor**: Every packaged `.bin` undergoes a full container round-trip decryption, dual `CRC-16/CCITT` verification, 16-bit glyph offset bounds verification, and a byte-level whitelist diff check across all `8,650,750` bytes of `b750105a.bin`.

---

## 1. Firmware Builds & Checksums

All builds are located in [`D7000Update/vietnamese/`](D7000Update/vietnamese/), measure exactly **`9,437,314` bytes**, and carry valid container `CRC-16/CCITT` (`0xb2ff`):

| Build Variant | File Path | SHA-256 Checksum | Description |
| :--- | :--- | :--- | :--- |
| **`STOCK`** | [`D7000Update/D7000_0105.bin`](D7000Update/D7000_0105.bin) | `a100e3299c8679bdbd04be97a5dfbe73cfcecc8a84eb131b7fb677552fd7c831` | Official unmodified Nikon D7000 A 1.04 / B 1.05 firmware package. |
| **`VI_CANARY`** | [`D7000Update/vietnamese/D7000_0105_VI_CANARY.bin`](D7000Update/vietnamese/D7000_0105_VI_CANARY.bin) | `91997e87838c4c1a258b2b03ef01dce4cdde42f08215fc170eaa20fa13cc41f6` | **Stage 1 Canary Test**: Relocates Page 2/3 fonts to `0x781000` and renames `Indonesia` → `Việt Nam` (9 bytes in-place); leaves Language 20 string tables 100% stock. |
| **`VI_SAFE`** | [`D7000Update/vietnamese/D7000_0105_VI_SAFE.bin`](D7000Update/vietnamese/D7000_0105_VI_SAFE.bin) | `c9ea7a8398563ddc21263fccf3e351793236950a47f15352d24b8ed1965ff0a6` | **Stage 2 Pure Localization (Recommended)**: Complete 134-glyph Vietnamese font + 2,880 translated UI strings in-place, with zero code patches. |
| **`VI_MOD`** | [`D7000Update/vietnamese/D7000_0105_VI_MOD.bin`](D7000Update/vietnamese/D7000_0105_VI_MOD.bin) | `26c8abfa23a844912591431af990dc519a865222e068f1aea769a822d0251061` | **Stage 3 Localization + 5 NikonPatch Mods**: Includes everything in `VI_SAFE` plus 5 byte-verified Fujitsu FR80 instruction patches. |

---

## 2. Safe 3-Stage Flashing & Rollback CLI (`recovery_helper.py`)

```powershell
# Verify stock & custom builds, lock a clean recovery copy, and generate SHA256SUMS.txt
python recovery_helper.py backup

# Stage 1: Stage & verify the Canary build on SD card (replace E:\ with your SD card drive)
python recovery_helper.py stage canary E:\
python recovery_helper.py verify-sd E:\

# Stage 2: Stage & verify the pure Vietnamese build (VI_SAFE)
python recovery_helper.py stage safe E:\
python recovery_helper.py verify-sd E:\

# Stage 3 (Optional): Stage & verify the Vietnamese + NikonPatch build (VI_MOD)
python recovery_helper.py stage mod E:\
python recovery_helper.py verify-sd E:\

# Rollback: Stage & verify the original STOCK firmware onto the SD card at any time
python recovery_helper.py stage stock E:\
python recovery_helper.py verify-sd E:\
```

---

## 3. Repository Structure

```text
├── unpack_nikon.py              # EXPEED 3-layer XOR firmware (.bin) & NKLD (.BIN) unpacker
├── vietnamese_font.py           # 36px Vietnamese bitmap font generator & Page 2/3 table relocator
├── extract_strings.py           # Lossless tokenizer & extractor for all 22 language pointer tables
├── make_translations.py         # Complete English -> Vietnamese translation dictionary & validator
├── patch_vietnamese.py          # Builder for VI_CANARY, VI_SAFE, VI_MOD + anti-brick whitelist auditor
├── recovery_helper.py           # Stock backup locker, SD card stager & CRC16/SHA-256 verifier
├── D7000Update/
│   ├── D7000_0105.bin           # Official stock Nikon D7000 v1.05 firmware package
│   ├── unpacked/                # Decrypted a750010400.bin (A 1.04) & b750105a.bin (B 1.05)
│   └── vietnamese/
│       ├── D7000_0105_VI_CANARY.bin
│       ├── D7000_0105_VI_SAFE.bin
│       ├── D7000_0105_VI_MOD.bin
│       ├── ROLLBACK_GUIDE_VI.md # Detailed 3-stage flashing & blind rollback guide
│       ├── font_preview.png     # 134 Vietnamese 36px glyph sheet rendered from firmware
│       ├── menu_preview.png     # Vietnamese menus & dialogs rendered from firmware
│       ├── extracted_en.json    # Tokenized 2,880 English string slots
│       ├── translations_vi.json # Validated Vietnamese string map
│       └── recovery_stock/
│           ├── D7000_0105.bin   # Locked stock recovery firmware copy
│           └── SHA256SUMS.txt   # SHA-256 & CRC16 manifest for all 4 firmware packages
└── DCDATAUpdate/
    ├── NKLD0218.BIN             # Official Nikon Distortion Control Data v2.18
    └── unpacked/                # Decrypted NKLD payload & 307 extracted lens profile entries
```

---

## 👤 Tác giả & Bản quyền / Author & Credits

- **Phát triển & Phân phối bởi / Developed & Distributed by**: **[xDuyHoangg](https://github.com/xDuyHoangg)**
- **Repository**: [https://github.com/xDuyHoangg/nikon-d7000-vietnamese](https://github.com/xDuyHoangg/nikon-d7000-vietnamese)
- **Tuyên bố miễn trừ trách nhiệm / Disclaimer**: Việc cập nhật firmware máy ảnh luôn tiềm ẩn rủi ro phần cứng nếu mất nguồn hoặc thẻ nhớ lỗi. Luôn sạc pin `EN-EL15 >= 80%`, dùng thẻ SD đã format trên máy ở `Slot 1` và tuân thủ đúng hướng dẫn nạp 3 bước trong [`ROLLBACK_GUIDE_VI.md`](D7000Update/vietnamese/ROLLBACK_GUIDE_VI.md).
