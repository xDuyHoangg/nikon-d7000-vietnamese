# Phương Án B: Nạp Từng Bước & Khôi Phục Về Bản Zin (Nikon D7000 v1.05)

## 1. Vì sao D7000 không thể tự auto-rollback A/B trong chip flash?
- Chip NOR Flash của Nikon D7000 chỉ có **1 slot duy nhất** (không có phân vùng A/B dự phòng song song).
- Trong lúc cập nhật, **trình nạp của firmware zin đang chạy trên máy** thực hiện xóa/ghi flash; file `.bin` mới không thể can thiệp để tạo backup hay tự rollback khi đang flash.
- Giữ nguyên **100% `a750010400.bin` zin** là lớp bảo vệ quan trọng nhất để không bao giờ làm hỏng bootloader/updater.

Phương án B thực tế là **chia rủi ro làm 3 bước** bằng bản test trung gian `VI_CANARY` + **khóa sẵn bản zin kiểm chứng SHA-256** để flash đè về zin bất kỳ lúc nào (kể cả khi menu hiển thị bị lỗi chữ).

---

## 2. Quy trình nạp 3 bước an toàn (dùng `recovery_helper.py`)

### Bước 0: Tạo & khóa bản backup zin trước khi động vào máy ảnh
```powershell
python recovery_helper.py backup
```
Lệnh này kiểm tra toàn bộ CRC16 + SHA-256 của bản zin và các bản build, lưu bản zin chuẩn tại `D7000Update\vietnamese\recovery_stock\D7000_0105.bin` kèm `SHA256SUMS.txt`.

### Bước 1: Flash bản `VI_CANARY` trước (test font + vùng nhớ `0x781000`)
- Trước khi flash: **giữ ngôn ngữ trên D7000 là `English`** (không để sẵn `Indonesia`).
- Chép bản Canary lên thẻ SD (thay `E:\` bằng ổ thẻ SD của bạn):
```powershell
python recovery_helper.py stage canary E:\
python recovery_helper.py verify-sd E:\
```
- Nạp firmware trên D7000 (`SETUP MENU` -> `Firmware version` -> `Update` -> `Yes`).
- Kiểm tra sau khi khởi động lại:
  - Máy boot lên **tiếng Anh** bình thường.
  - Vào `SETUP MENU` -> `Language(LANG)`: thấy mục **`Việt Nam`** (chữ `ệ` hiển thị sắc nét, đúng dấu).
  - Nếu thấy chữ `Việt Nam` chuẩn: chứng tỏ 100% máy thật đọc vùng font mới `0x781000` ổn định. (Không cần chuyển sang tiếng Việt ở bước Canary vì Lang 20 vẫn là tiếng Indonesia gốc).

### Bước 2: Flash bản `VI_SAFE` (tiếng Việt đầy đủ, không mod code)
```powershell
python recovery_helper.py stage safe E:\
python recovery_helper.py verify-sd E:\
```
- Nạp lên D7000, máy vẫn khởi động bằng tiếng Anh trước -> vào `Language(LANG)` chọn **`Việt Nam`** -> kiểm tra menu, hộp thoại, chế độ chụp/xem ảnh.

### Bước 3 (Tùy chọn): Flash bản `VI_MOD` (tiếng Việt + 5 mod NikonPatch)
Chỉ nạp sau khi `VI_SAFE` đã chạy ổn định trên thân máy:
```powershell
python recovery_helper.py stage mod E:\
python recovery_helper.py verify-sd E:\
```

---

## 3. Khôi phục về bản Zin ("Bấm Phím Mù" / Blind Rollback)
D7000 cho phép nạp đè bản `1.05` zin lên `1.05` mod. Kể cả khi chữ trên màn hình bị lỗi không đọc được, vị trí nút/menu **không đổi**:

1. Chép bản zin chuẩn lên thẻ SD từ thư mục backup (hoặc dùng `recovery_helper.py`):
   ```powershell
   python recovery_helper.py stage stock E:\
   python recovery_helper.py verify-sd E:\
   ```
   *(Đảm bảo `verify-sd` báo `build=STOCK` và chỉ có duy nhất 1 file `D7000_0105.bin` ở thư mục gốc thẻ SD).*
2. Lắp thẻ SD vào **Slot 1** trên D7000, bật máy và bấm đúng chuỗi phím sau:
   - Nhấn **`MENU`**.
   - Nhấn **`Trái`** trên phím 4 chiều để nhảy sang thanh icon bên trái.
   - Nhấn **`Xuống`** tới icon thứ 4 từ trên xuống (**hình cờ-lê — SETUP MENU**).
   - Nhấn **`Phải`** để vào danh sách `SETUP MENU`.
   - Nhấn **`Lên` 1 lần** từ đầu danh sách (hoặc cuộn xuống **dòng cuối cùng** — đó là `Firmware version`), nhấn **`OK`**.
   - Chọn dòng **`Update`** (dòng dưới `A` / `B`), nhấn **`OK`**.
   - Nhấn **`Lên`** chọn **`Yes`** (dòng trên trong hộp xác nhận), nhấn **`OK`** để máy bắt đầu nạp lại bản zin.

---

## 4. Checklist an toàn bắt buộc trước mỗi lần flash
- Pin EN-EL15 sạc đầy **>= 80%** (tuyệt đối không flash khi pin yếu).
- Thẻ SD đã được **format trực tiếp trên D7000** và cắm ở **Slot 1**.
- Thư mục gốc thẻ SD chỉ có **duy nhất 1 file `D7000_0105.bin`** (`9,437,314` byte), luôn chạy `verify-sd` sau khi copy để chống lỗi thẻ nhớ/USB reader.
- Không tắt nguồn, không mở nắp thẻ, không bấm nút khi màn hình đang báo cập nhật.

