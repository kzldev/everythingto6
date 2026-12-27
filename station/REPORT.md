# SPEC A — Báo cáo đo (đang dở)

Trạng thái: **chưa đủ ma trận**, mới đo 1 host × 1 cáp.

## Host và cáp

| Host | OS | Cổng | Cáp | Ghi chú |
|---|---|---|---|---|
| Mac mini M1 (NINH.local) | macOS 15.6.1 arm64 | USB-A, cắm trực tiếp (theo Ninh) | 1 cáp Lightning (không rõ zin/lô) | host duy nhất trong workspace này |
| Mac Intel / Linux x86 / RPi | — | — | — | không có trong workspace |

Công cụ pwn thử: `gaster` (Legacy-iOS-Kit bin/macos), `ipwnder -p`, `gaster reset`.

## Kết quả tới nay (label M1-mac-mini / USB-A hub / cable-1)

| # | Thời điểm | pwn | Thời gian | Lỗi |
|---|---|---|---|---|
| 1 | 23:27:17 | ✗ | 50 s | gaster hung (timeout) |
| 2 | 23:32:19 | ✗ | 50 s | gaster hung (timeout) |
| 3 | 23:35:00 | ✗ | 50 s | gaster hung (timeout) |
| 4 | 23:36:54 | ✗ | 50 s | gaster hung (timeout) |
| manual | 16:40 (sau đó) | ✗ | >90 s | gaster pwn không in gì, máy về Recovery |
| manual | 16:43 | ✗ | ~5 s | ipwnder -p: "Failed to reconnect to device" |
| manual | 16:51 | ✗ | >65 s | gaster pwn treo, máy vẫn DFU |

Chi tiết lần 5 (chạy nền, theo dõi USB 20 s): máy giữ `DFU Mode` suốt 20 s, gaster không in gì, USB serial `CPID:8960 ...` không có `PWND` → chưa pwn được.

## Nhận xét

- Trước đây trên đúng Mac này, một lần boot thành công (23:09) đã pwn qua `gaster pwn` → tức là có thể thành công, nhưng 7 lần sau đó đều thất bại (tỉ lệ đo được 0/4 tự động + 3 lần tay).
- Triệu chứng giống checkm8 thất bại ở bước PATCH/không re-enumerate được; `ipwnder` báo thẳng "Failed to reconnect to device".
- Có tài liệu ghi nhận checkm8/gaster kém tin cậy trên Apple Silicon khi qua USB-C (workaround: USB-A hoặc USB-C→USB-A adapter) — máy này đang USB-A.

## Kết luận tạm

Theo tiêu chí SPEC A: host này đang **< 70%** → chưa đóng hộp trạm. Đề xuất:
1. Thử cáp khác (cáp zin Lightning) hoặc cổng USB-A khác.
2. Thử host khác (Mac Intel / Linux x86 / RPi) nếu có.
3. Chỉ đóng hộp khi có host ≥ 90% pwn trong 20 lần.
