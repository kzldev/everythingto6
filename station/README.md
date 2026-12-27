# Boot station — iPhone 5s iOS 6

Cắm máy vào, đưa vào DFU, không bấm gì nữa: trạm chờ DFU, pwn checkm8, gửi chuỗi boot `boot-ios6.sh full`, rồi xác nhận SpringBoard lên qua SSH.

## Dùng nhanh

```sh
./station/bootstation.sh            # trạm chạy liên tục (chờ DFU mãi)
./station/install-launchd.sh         # cài LaunchAgent, tự chạy khi đăng nhập
./station/install-launchd.sh uninstall
```

Đưa máy vào DFU (Power 3 s → thêm Home 10 s → thả Power giữ Home 10 s), trạm tự làm phần còn lại. Log ở `work/station/bootstation.log`.

## Đo độ tin cậy

```sh
./station/measure.sh --attempts 20 --label "M1 mini / hub / cáp A"
```

Mỗi lần đo mới cần sếp đưa máy về DFU bằng tay (script chỉ pwn + boot, đúng SPEC A). Kết quả ghi CSV `work/station/measure-*.csv` (pwn_ok, pwn_ms, lỗi, boot_ok, boot_ms).

## Cứu khi pwn fail

- Tự động: trạm thử tối đa `MAX_PWN` lần (mặc định 3, chờ 2 s rồi 4 s giữa các lần).
- Nếu vẫn fail: rút cắm cáp USB, đưa lại vào DFU; trạm tự nhận lại.
- Kiểm tra tay: `~/Legacy-iOS-Kit/bin/macos/irecovery -q` phải ra `MODE: DFU` và `PRODUCT: iPhone6,1`.

## Ghi chú

- Không flash, không ghi gì lên máy — chỉ pwn + gửi boot chain.
- Lock file `work/station/bootstation.lock` chống chạy trùng; PID nằm trong đó.
- Dừng: Ctrl-C hoặc `launchctl bootout gui/$(id -u)/com.kzldev.ios6bootstation`.
