# Tutorial: iOS 6.1.4 on an iPhone 5s from a Mac

This is the short version of everything you need: one-time setup, flashing, and booting the phone again the next day.

English is first, Tiếng Việt is below.

---

## English

### What you need

- A Mac with Apple silicon (macOS 13 or newer) or a Linux x86_64 PC, about 30 GB free.
- An iPhone 5s — **iPhone6,1 / n51ap only** — and a USB cable (USB-A is the most reliable).
- Python 3 with Tk (the macOS system Python or Homebrew `python-tk`), and Xcode command line tools + Homebrew `ldid`.
- [Legacy iOS Kit](https://github.com/LukeZGD/Legacy-iOS-Kit) at `~/Legacy-iOS-Kit`.
- The firmware files in `ipsw/`: `iPhone5,1_6.1.4_10B350.ipsw`, `iPhone6,1_10.2.1_14D27.ipsw`, `iPhone8,4_10.2.1_14D27.ipsw`, and `boot/keys.txt` with the 5s 10.2.1 iBSS/iBEC keys.

> Installing erases the whole phone: iOS, all data, the partition table. You cannot go back without a full restore. Keep no real accounts or private data on it — there is no working SEP, so keychain items are only obfuscated.

### 1. Open the Manager

Open `ios6-manager.dmg` from the [v1.0.0 release](https://github.com/kzldev/everythingto6/releases/tag/v1.0.0) and drag **iOS 6 Manager** to Applications. Or download `ios6-manager.tar.gz`, unpack it, then:

- double-click **iOS 6 Manager.app**, or
- run `./launch.sh` from the folder, or
- run `python3 manager/ios6_manager.py`.

On Linux, download `ios6-manager-linux.tar.gz` (or the `ios6-manager-x86_64.AppImage`) from the same release and run `./launch.sh` (or copy `linux/ios6-manager.desktop` to `~/.local/share/applications/`).

The manager needs Python 3 with a working Tk. If no such Python is found, the app shows a dialog telling you to run `brew install python-tk`.

If something is missing on the Mac, open **Settings**: it lists Xcode tools, ldid, Legacy iOS Kit, the firmware files and boot keys, and has buttons **Run macOS setup**, **Download firmware** and **Write boot keys** for them.

Click **Select** on the iOS 6.1.4 card. The switch **Tiếng Việt / English** is in the top-right corner.

### 2. Put the phone in DFU mode

Every step that talks to the phone starts from DFU. The Manager has a wizard with a countdown, or do it by hand:

1. Plug the phone into the Mac with a USB cable and turn it completely off.
2. Hold **Power** for 3 seconds.
3. Keep holding **Power** and also press and hold **HOME** for 10 seconds.
4. Let go of **Power**, keep holding **HOME** for 10 more seconds.
5. The screen stays black — that is DFU. The Manager shows a green check and moves on by itself.

### 3. Install iOS 6 (once)

Press **Set up my phone** and follow the steps. If you prefer to run them one by one, use the **One step at a time** buttons:

| Button | What it does |
| --- | --- |
| **Prepare** | Downloads/decrypts firmware, builds `boot/*.img4` |
| **Build iBoot** | Patches iBSS / iBEC for the 5s |
| **Build kernel** | Patches the 10.2.1 kernel for 4K pages |
| **Build rootfs** | Builds the iOS 6 root file system and flash image |
| **Check storage** | Read-only look at the phone's NAND (DFU needed) |
| **Flash (one pass)** | Writes the new partition table, then iOS 6 (DFU needed; run twice) |
| **Boot iOS 6** | Sends the boot chain from DFU |
| **Update tools** | `git pull --ff-only` + `tools/setup-macos.sh` |

The Manager waits for the phone to enter DFU by itself when a step needs it. The two flash passes are:

1. First pass writes the new partition table and the phone reboots.
2. Second pass formats the partitions and writes iOS 6, then reboots.

After that, hit **Boot my phone**. The screen shows iOS 6, and the script restarts SpringBoard once SSH is up so touch works.

### 4. Every day after that

This port is **tethered**: the phone does not boot on its own.

1. Plug the phone into the Mac.
2. Put it in DFU mode (step 2 above).
3. Press **Boot my phone**, or run `./boot-ios6.sh full`.

If touch stops responding after a boot, the boot script already runs `killall SpringBoard`; if it still happens, SSH in and run `killall SpringBoard` yourself.

### 5. From the terminal

```sh
./prepare.sh && ./build-iboot.sh && ./build-kernel.sh && ./build-rootfs.sh
./boot-ssh.sh check && ./disk-check.sh
echo "checked" > work/flash/CHECK_OK
./boot-ssh.sh install && ./flash-ios6.sh     # pass 1
./boot-ssh.sh install && ./flash-ios6.sh     # pass 2 (DFU again)
./boot-ios6.sh full                          # boot
```

### Troubleshooting

- **gaster hangs** while entering pwned DFU: run `timeout 50 ~/Legacy-iOS-Kit/bin/macos/gaster pwn`, then `SKIP_PWN=1 ./boot-ios6.sh full`.
- **Phone not detected**: `~/Legacy-iOS-Kit/bin/macos/irecovery -q` should say `MODE: DFU` and `PRODUCT: iPhone6,1`. Replug the cable, try another USB-A port.
- **DFU failed**: if you see the Apple logo, Power was held too long; if you see "Connect to iTunes", it went to Recovery mode. Turn it off and try again.
- **SSH does not connect after boot**: wait 30 seconds. `tools/ssh6.sh` tries both the private usbmuxd socket and `/var/run/usbmuxd`.
- **No touch**: `bash -c '. tools/ssh6.sh; S "killall SpringBoard"'`.

---

## Tiếng Việt

### Cần gì

- Mac chip Apple silicon (macOS 13+) hoặc PC Linux x86_64, trống khoảng 30 GB.
- iPhone 5s — **chỉ iPhone6,1 / n51ap** — và cáp USB (cáp USB-A ổn định nhất).
- Python 3 có Tk, Xcode command line tools và Homebrew `ldid`.
- [Legacy iOS Kit](https://github.com/LukeZGD/Legacy-iOS-Kit) ở `~/Legacy-iOS-Kit`.
- Firmware trong `ipsw/`: `iPhone5,1_6.1.4_10B350.ipsw`, `iPhone6,1_10.2.1_14D27.ipsw`, `iPhone8,4_10.2.1_14D27.ipsw`, và `boot/keys.txt` chứa key iBSS/iBEC 10.2.1 của 5s.

> Cài đặt sẽ **xoá sạch điện thoại**. Không lùi lại được nếu không restore. Đừng để tài khoản thật hay dữ liệu riêng tư trên máy.

### 1. Mở Manager

Mở `ios6-manager.dmg` trong [release v1.0.0](https://github.com/kzldev/everythingto6/releases/tag/v1.0.0) rồi kéo **iOS 6 Manager** vào Applications. Hoặc tải `ios6-manager.tar.gz`, giải nén, rồi:

- nhấp đôi **iOS 6 Manager.app**, hoặc
- chạy `./launch.sh`, hoặc
- chạy `python3 manager/ios6_manager.py`.

Trên Linux, tải `ios6-manager-linux.tar.gz` (hoặc `ios6-manager-x86_64.AppImage`) trong cùng release rồi chạy `./launch.sh` (hoặc chép `linux/ios6-manager.desktop` vào `~/.local/share/applications/`).

Manager cần Python 3 có Tk dùng được. Nếu không tìm thấy, app sẽ hiện hộp thoại nhắc chạy `brew install python-tk`.

Nếu máy còn thiếu gì, mở **Settings**: có bảng kiểm Xcode, ldid, Legacy iOS Kit, firmware và key boot, kèm nút **Chạy setup macOS**, **Tải firmware**, **Ghi key boot**.


Bấm **Chọn** ở thẻ iOS 6.1.4. Nút đổi **Tiếng Việt / English** ở góc trên bên phải.

### 2. Đưa máy vào DFU

Mọi bước nói chuyện với điện thoại đều bắt đầu từ DFU. Manager có wizard đếm ngược, hoặc làm tay:

1. Cắm cáp vào Mac, tắt hẳn điện thoại.
2. Giữ **Power** 3 giây.
3. Giữ **Power** và nhấn giữ thêm **HOME** 10 giây.
4. Thả **Power**, vẫn giữ **HOME** thêm 10 giây.
5. Màn hình đen — đó là DFU. Manager tự nhận và chạy tiếp.

### 3. Cài iOS 6 (một lần)

Bấm **Set up my phone** và làm theo các bước. Nếu muốn tự chạy từng bước, dùng mục **Từng bước một**:

| Nút | Chức năng |
| --- | --- |
| **Chuẩn bị** | Tải/giải mã firmware, tạo `boot/*.img4` |
| **Build iBoot** | Patch iBSS / iBEC cho 5s |
| **Build kernel** | Patch kernel 10.2.1 cho trang 4K |
| **Build rootfs** | Build rootfs iOS 6 và ảnh flash |
| **Kiểm tra bộ nhớ** | Đọc NAND ở chế độ chỉ đọc (cần DFU) |
| **Flash (một lượt)** | Ghi partition table mới rồi ghi iOS 6 (cần DFU; chạy 2 lần) |
| **Boot iOS 6** | Gửi chuỗi boot từ DFU |
| **Cập nhật công cụ** | `git pull --ff-only` + `tools/setup-macos.sh` |

Hai lượt flash:

1. Lượt 1 ghi partition table mới, máy tự reboot.
2. Lượt 2 format phân vùng, ghi iOS 6, reboot.

Sau đó bấm **Boot my phone**. Máy lên iOS 6, script tự restart SpringBoard khi SSH lên để cảm ứng hoạt động.

### 4. Những lần sau

Bản port này là **tethered**: máy không tự boot.

1. Cắm cáp vào Mac.
2. Vào DFU (bước 2).
3. Bấm **Boot my phone**, hoặc chạy `./boot-ios6.sh full`.

### 5. Dòng lệnh

```sh
./prepare.sh && ./build-iboot.sh && ./build-kernel.sh && ./build-rootfs.sh
./boot-ssh.sh check && ./disk-check.sh
echo "checked" > work/flash/CHECK_OK
./boot-ssh.sh install && ./flash-ios6.sh     # lượt 1
./boot-ssh.sh install && ./flash-ios6.sh     # lượt 2 (vào DFU lại)
./boot-ios6.sh full                          # boot
```

### Xử lý sự cố

- **gaster treo** khi pwn: chạy `timeout 50 ~/Legacy-iOS-Kit/bin/macos/gaster pwn`, rồi `SKIP_PWN=1 ./boot-ios6.sh full`.
- **Không thấy máy**: `~/Legacy-iOS-Kit/bin/macos/irecovery -q` phải ra `MODE: DFU` và `PRODUCT: iPhone6,1`. Rút cắm lại cáp, thử cổng USB-A khác.
- **Vào DFU không được**: thấy logo Apple là giữ Power lâu quá; thấy "Connect to iTunes" là máy vào Recovery. Tắt đi làm lại.
- **SSH không vào sau boot**: chờ 30 giây; `tools/ssh6.sh` thử cả socket usbmuxd riêng lẫn `/var/run/usbmuxd`.
- **Mất cảm ứng**: `bash -c '. tools/ssh6.sh; S "killall SpringBoard"'`.
