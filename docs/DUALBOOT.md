# SPEC B — Nghiên cứu dualboot: giữ iOS stock + iOS 6 lai (kiểu Divise)

Trạng thái: **nghiên cứu + thiết kế**, chưa flash lại, chưa repartition. Mọi bước phá huỷ chờ Ninh gật riêng.

## 1. GPT hiện tại (sau Pass 2)

Từ `skeuse_gpt.py` (layout `clean`) và `df` trên máy đang boot iOS 6:

| Entry | Thiết bị | Tên | Loại GUID | Dung lượng |
|---|---|---|---|---|
| 0 | disk0s1 | Data | HFS+ (`48465300-0000-11AA-AA11-00306543ECAC`) | ~12.8 GB (phần còn lại) |
| 1 | disk0s2 | SkeuSE_Root | HFS+ (`48465300-...`) | 3.22 GB (root iOS 6) |
| 2.. | — | trống | — | — |

- Block 4096 B, tổng 16,000,000,000 B (16 GB).
- Root mount ở `/`, Data (`/private/var`) mount ở `/dev/disk0s1`.
- **Không còn** APFS container, không Recovery, không còn iOS stock. Muốn dualboot phải chia lại GPT và thêm ít nhất 1 container/partition cho stock.

## 2. Muốn thêm stock thì chia thế nào (16 GB)

Một bản iOS 12.5.x (hoặc 10.3.3) restore đầy đủ trên 5s cần cỡ 3.5–4 GB cho root + data. Với 16 GB, tối thiểu 4 nhân:

- SkeuSE_Root 3.22 GB (giữ nguyên)
- Data iOS 6: ~4.5 GB (thay vì 12.8 GB)
- Stock root ~4 GB
- Stock Data: phần còn lại ~3.5 GB

Vì GPT hiện tại đã gom hết vào 2 entry, mọi phương án đều **phải thay đổi GPT** (vùng usable area) — không có kiểu "resize volume" HFS+ an toàn có thể quay lui nhanh như APFS.

Hướng làm ít phá nhất: giữ GPT hiện tại làm bản gốc, nhưng KHÔNG ghi gì lên máy cho tới khi chốt phương án với Ninh và có SHSH.

## 3. Tiền lệ dualboot trên 64-bit A7

- **Divisé (MatthewPierson/Divise)** — dualboot arm64 kiểu APFS: tạo thêm volume `SystemB`, `DataB` trong cùng APFS container, rsync rootfs vào, rồi boot hệ thứ hai bằng checkm8 (Ramiel / PyBoot). Chỉ hỗ trợ iOS 10–14 vì dựa vào APFS + Snapshot + SEP có sẵn. Không áp dụng trực tiếp cho iOS 6 (HFS+).
- **PyBoot** (MatthewPierson/PyBoot) — tether boot hệ thứ hai: có tuỳ chọn `--dualboot disk0s1s3`; hỗ trợ iPhone 5s/6/6s/SE1.
- **Ramiel** — GUI dùng PyBoot/checkm8 để boot hệ thứ hai.
- **CoolBooter / coolbooter** (32-bit A5/A6) — kiểu tham chiếu cho cơ chế chọn partition; không chạy trên 5s.
- **SundanceInH2A / nyansatan dualboot** — tài liệu 32-bit về partition chọn boot qua biến NVRAM `boot-partition`, iBoot `mount_upgrade_hfs`.
- **Ramiel/PyBoot với 5s** — chỉ chứng minh khả năng tether boot; chưa ai công khai dualboot iOS 6 + iOS 12 trên n51.

## 4. Cơ chế chọn hệ boot (điểm quyết định)

- Boot thường: iBoot đọc `boot-partition` từ NVRAM nếu có (cơ chế OTA "upgrade partition") — 32-bit dùng nhiều; A7 64-bit cần kiểm chứng (chưa test trên máy).
- Boot iOS 6 hiện tại: **không qua iBoot thường** mà qua DFU/checkm8 (pwn) do máy tính cầm: gửi iBSS/iBEC/kernel đã patch. Vì vậy:
  - iOS stock có thể boot thường nếu dữ liệu và GPT của nó hợp lệ.
  - iOS 6 luôn qua DFU → không đụng gì tới NVRAM `boot-partition` (linh hoạt hơn).
- Nếu muốn `boot-partition` để chọn 2 bên thì phải: ghi NVRAM từ ramdisk/DFU (có thể dùng `nvram -p`/DFU `irecovery -c setenv`), kiểm chứng iBoot 64-bit có đọc được hay không **trước** khi repartition.
- Rủi ro: đặt `boot-partition` sai có thể làm stock bật sai slot → treo; khắc phục bằng restore hoặc DFU.

## 5. Keybag / SEP / Data

- iOS 12 stock: Data **APFS-encrypted**, khoá gắn SEP + passcode. Nếu restore stock xong rồi flash lại iOS 6 → keybag mất, data stock không đọc được nữa.
- iOS 6 port: không mã hoá kiểu APFS; Data là HFS+ thường.
- Vì vậy 2 Data phải **tách riêng** (không dùng chung); iOS 6 không đụng tới Data stock.
- Activation record của stock: kiểm chứng trên iPhone 5s hiện tại — máy đang chạy iOS 6 nên activation của iOS 12 đã mất khi flash Pass 2; muốn stock có activation cần tạo activation ticket / hacktivation lại sau khi restore (chưa thử).

## 6. Baseband / SEP firmware

- iOS 6 port đang dùng SEP của bản iOS 6 lai (keybag kiểu cũ), baseband một phần do iOS 10 modem firmware xử lý.
- Stock restore sẽ cài lại baseband + SEP firmware đúng bản (signed). Sau restore, DFU boot iOS 6 vẫn chạy được vì DFU dùng iBSS/iBEC riêng — không phụ thuộc SEP stock.
- Nếu stock cần nhận sóng, cần baseband+activation khớp phiên bản đã restore. Mất sóng/ kẹt activation khi restore là rủi ro đã biết.

## 7. Đường quay lui

| Từ trạng thái | Về iOS 6 lai hiện tại | Về stock sạch |
|---|---|---|
| iOS 6 (now) | đang ở đây | restore iTunes/Finder iOS 12.5.x (signed? cần kiểm tra Apple còn sign không) |
| Dualboot | xoá GPT viết lại layout `clean` + flash Pass 1/2 (đã có script) | restore |
| NVRAM `boot-partition` khác | `nvram -d boot-partition` qua DFU/ramdisk | restore |

Bước không quay lui: nếu ghi NVRAM làm mất khả năng DFU (hiếm) hoặc restore mất SHSH ios cũ; mọi bước restore sẽ xoá Data.

## 8. Kế hoạch thực thi có cổng dừng

1. **Không phá huỷ**: đọc GPT hiện tại (DDEF/SSH ramdisk), đọc NVRAM `nvram -p`, lưu báo cáo — cần Ninh gật? chỉ đọc.
2. **Kiểm chứng NVRAM iBoot 64-bit** (chưa phá huỷ): thử `irecovery -c "setenv boot-partition 2"` (DFU) → boot thường → xem có chọn partition khác không. Nếu iBoot phớt lờ biến này → dualboot kiểu boot thường bất khả thi trên A7, chỉ còn kiểu "iOS 6 luôn qua DFU".
3. **Cổng ERASE (cần Ninh gật riêng)**: tạo lại GPT 4 entry + tạo Data stock + restore iOS 12 (hoặc 10.3.3) → cấu hình.
4. **Cổng ERASE 2**: flash lại iOS 6 lai vào phần SkeuSE_Root; boot lại qua DFU.
5. **Kiểm tra**: boot stock (không DFU), boot iOS 6 (DFU), kiểm tra baseband/activation.

## 9. Kết luận sơ bộ

- **Khả thi về lý thuyết**, nhưng không có tiền lệ ai đã làm đúng cặp iOS 6 + iOS 12 trên 5s (Divisé chỉ APFS iOS 10+).
- Tối thiểu cần: SHSH blobs iOS 12.5.x (hoặc 10.3.3) cho máy này, chấp nhận mất toàn bộ dữ liệu iOS 6 hiện tại, và một lần ERASE.
- Trước khi ERASE phải trả lời được bằng thực nghiệm câu hỏi số 4 ở trên: iBoot A7 có đọc `boot-partition` hay không.

## 10. Đọc fork Olsro/Legacy-iOS-Kit: có untether được 5s không?

Nguồn: tarball `Olsro/Legacy-iOS-Kit@main` (2026-11-29), bung ở `~/.capy/work/olsro-lik`.
**Kết luận: không.** Fork không chứa cơ chế nào bỏ được bước pwnDFU trên A7.

- "Untether" trong `restore.sh` chỉ là untether **jailbreak 32-bit** (`aquila_4/6/7`,
  `everuntether`, `daibutsu`, `g1lbertJB`, `greenpois0n`) chép vào rootfs sau khi dfu-boot;
  là hook mức launchd, không phải bỏ chữ ký boot. Không có payload arm64/iOS 6.
- `olsn0w` (iOS 5–8) nhắm A5/A6 32-bit (4S, 5, iPad 3/4, touch 5…). Danh sách "restoring
  tethered" trong README không có iPhone 5s; 5s chỉ có hạ 10.3.3 (OTA signed), restore
  bằng SHSH và SSH ramdisk.
- Dualboot duy nhất trong fork là **FourThree Utility** (iPad 2 → iOS 4.3.x), 32-bit, dựa
  trên LLB/kernelcache 6.1.3 đã patch + app cài trên iOS 6. Không có bản tương đương A7.
- "Boot relay" của olsn0w (`resources/olsn0w/bootchain.py`, `a5_loader.py`) là chuỗi
  iBSS/iBEC patch trong bộ nhớ, vẫn phải pwnDFU mỗi lần boot; `kloader` chỉ chạy sau khi
  đã vào được hệ thống (32-bit).
- Với 5s, boot vẫn là checkm8 qua USB (`gaster pwn` → iBSS → iBEC → kernel, xem
  `boot-ios6.sh`). BootROM là ROM nên không có gì ghi xuống NAND để khỏi pwn lại; fork
  còn ghi nhận tỉ lệ pwn A7 thấp — khớp với số đo của station.
- "Xoá phân vùng, chỉ còn iOS 6" chỉ là thay toàn bộ NAND, tức Pass 1/2 mình đã chạy;
  không đổi cơ chế xác minh của BootROM/iBoot.

Muốn untether thật cần: bootrom exploit ghi được NAND (không có cho A7), hoặc iOS 6.1.4
được Apple ký cho 5s (chưa từng), hoặc SHSH có SEP/BB khớp (iOS 6 có trước A7 nên không
tồn tại). Fork không mở thêm hướng nào.

## Nguồn tham khảo

- [MatthewPierson/Divise](https://github.com/MatthewPierson/Divise)
- [MatthewPierson/PyBoot](https://github.com/MatthewPierson/PyBoot)
- [nyansatan — iOS dualboot](https://nyansatan.github.io/dualboot/patchingbootchain.html)
- [LukeZGD/SundanceInH2A](https://github.com/LukeZGD/SundanceInH2A)
- [Skeuse gpt tool](https://github.com/KiwiOnGit/Skeuse)
