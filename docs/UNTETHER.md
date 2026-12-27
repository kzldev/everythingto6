# Untether cho iPhone 5s (A7, n51ap) chạy iOS 6.1.4 — báo cáo nghiên cứu

Ngày: 28/12/2026, 06:00 (giờ Sài Gòn). Phạm vi: tìm mọi cách để 5s boot iOS 6.1.4 **không cần
máy tính/DFU mỗi lần**, dựa trên 4 nhánh nghiên cứu độc lập (BootROM, cơ chế chọn phân vùng,
toàn cảnh jailbreak trên 5s, prior art iOS 6 trên A7) + tài liệu của Skeuse/Sundance và cộng đồng.

## Kết luận ngắn

**Không còn đường untether công khai nào cho A7 iOS 6.1.4.** Mọi thứ đang chạy (Skeuse, Sundance
= bản 5s của mình, n0ir) đều tether: mỗi lần nguội phải vào DFU, `gaster pwn` (checkm8), rồi nạp
iBSS/iBEC/DeviceTree/kernel đã vá từ máy. Không có bootrom exploit nào ghi được NAND, không có
APTicket/SHSH cho 6.1.4 trên iPhone6,1, và không có jailbreak untether nào trên bất kỳ iOS nào
mà 5s chạy được (từ 10.3.3 trở lên chỉ còn semi-untether/semi-tether).

## Vì sao bắt buộc tether (chuỗi boot A7)

| Tầng | Ai xác minh | Ý nghĩa cho untether |
| --- | --- | --- |
| BootROM (mask ROM) | ROM | Không ghi được, không vá được. checkm8 chỉ chạy trong USB DFU mỗi lần boot |
| LLB (trong NAND) | BootROM, IMG4 + APTicket | Vá LLB trong NAND → BootROM từ chối → DFU |
| iBoot | LLB, IMG4 + APTicket | Vá iBoot trong NAND cũng không qua được |
| Kernelcache | iBoot | Chỉ nạp được kernel đã vá qua iBEC đã vá trong RAM |
| SEP | Apple, theo chip | iOS 6 trước SEP; iOS 6.1.4 chưa bao giờ được ký cho 5s (bản đầu tiên của 5s là 7.0.x) |

- checkm8 (CVE-2019-8900) chạy trên S5L8960 (A7) nhưng **chỉ trong RAM, qua USB DFU**, không
  persist (axi0mX: "works only in memory … doesn't persist after reboot").
- Không có root/APTicket cho 6.1.4 trên iPhone6,1: ipsw.me không có bản 6.x nào cho máy này,
  APTicket giả không làm được (ký bằng khoá Apple).
- SEP/A7 bắt đầu hỗ trợ IMG4 trên toàn chuỗi từ iOS 7.0.x; iOS 6.1.4 chỉ có rootfs/kernel 32-bit
  chạy trên kernel 10.2.1 đã vá nên không thể "đăng ký" với iBoot/SEP stock.

## Các hướng đã soi và loại

| Hướng | Kết quả | Vì sao |
| --- | --- | --- |
| checkm8 "untether" (ghi NAND, vá BootROM) | Không | BootROM là ROM; checkm8 không ghi NAND; ipwndfu không có tính năng đó cho A7. Có NAND-write chỉ từ iBSS/iBEC/ramdisk sau khi đã pwn (mỗi boot lại phải pwn) |
| NVRAM `boot-partition`, `boot-command=upgrade`, `boot-ramdisk`, `auto-boot`, `boot-args` | Không | iBoot 64-bit không cho chọn root unsigned; `boot-partition` chỉ là cơ chế 32-bit (SundanceInH2A, nyansatan, CoolBooter); mọi thứ iBoot nạp vẫn phải có APTicket |
| Dual-boot kiểu Divisé/PyBoot/Ramiel | Tethered | Chính tài liệu của họ: "only way to boot is via checkm8"; Divise "requires computer"; guide 64-bit "only boot with checkm8 … tethered" |
| kloader / ios-kexec-utils (kexec từ kernel) | Không | arm64 chỉ tới host iOS 7.0–8.4.1 + tfp0; không có bản arm64 cho iOS 10/12; hơn nữa cần host đã boot + jailbreak từ trước |
| Jailbreak untether trên 5s | Không có từ iOS 10 | Untether cuối cho A7 là evasi0n7/Pangu (7.x), Pangu8/TaiG (8.x), Pangu9 (9.0–9.0.2). Từ 10.3.3 → 12.5.x: doubleh3lix/Meridian/unc0ver/Chimera/Amethyst = semi-untether; checkra1n = semi-tether (DFU mỗi boot) |
| p0insettia(-plus) "fully untethered" | Không áp dụng | Chỉ iPhone 5 (A6, 32-bit), cần blobs iOS 7.1.x + iBoot exploit 32-bit |
| Cài iOS 10.3.3 (OTA signed) làm host để chainload iOS 6 | Không | 10.3.3 restore được không cần blobs trên A7, nhưng không có kloader arm64 cho 10.3.3; và 10.3.3 cũng chỉ semi-untether |
| Hướng hardware (JTAG, fault injection, SEP) | Không khả thi | `--demote` JTAG của checkm8 mất sau reboot; A7 SEP attack công khai thất bại; ghi NAND ngoài vẫn không forge được IMG4 |
| Fork Olsro/Legacy-iOS-Kit | Không | "Tethered restores" của fork chỉ cho A5/A6 32-bit; 5s chỉ có 10.3.3 OTA, SHSH restore, SSH ramdisk; "untether" trong kit là untether jailbreak 32-bit |

## Timeline ngắn (từ nghiên cứu cộng đồng + reddit)

- 2013-09: 5s ra mắt với iOS 7.0; 6.1.4 chưa từng ký cho n51ap.
- 2014: "impossible" (MacRumors).
- 2019-09: checkm8 công bố (A5–A11), nêu rõ không persist.
- 2019–2022: Divisé/PyBoot/Ramiel — dualboot arm64 nhưng tether.
- 2026-12-24: RosemGuy/Sundance (bản 5s của Skeuse) — README ghi rõ "Tethered".
- 2026-12-25: n0ir (iPod touch 6, A8) — "tethered", patched in memory.
- Reddit r/LegacyJailbreak: post "iOS 6 on iPhone 5S" (12/2026, ~219 up), các thread downgrade
  32-bit (CoolBooter/Legacy iOS Kit) — không có thread nào claim untether cho A7.

## Gợi ý ngắn (không thay đổi kết luận)

- Với phần cứng hiện tại: chấp nhận tether; tối ưu là làm bước DFU/pwn ổn định (station đã đo
  pwn A7 thất thường trên Mac mini này — host/cáp là điểm cần cải thiện).
- Chỉ một trong các điều sau mới đổi kết luận: (a) bootrom exploit A7 mới có khả năng ghi/ghi đè
  chuỗi verify; (b) Apple ký 6.1.4 cho iPhone6,1 (không bao giờ); (c) một kloader arm64 chạy
  tự động trước UI trên một OS nền signed kiểu iOS 10.3.3 (hiện chưa có), hoặc jailbreak untether
  trên OS nền đó (không có từ iOS 10).
- Theo dõi: checkra1n/pongoOS, Divisé, Sundance issues, r/LegacyJailbreak, LukeZGD status gist.

## Nguồn

- The Apple Wiki: checkm8, APTicket, Nonce, Bootrom, CoolBooter, Checkra1n
- axi0mX: ipwndfu, ios-kexec-utils; Ars Technica 2019-09-28 (axi0mX phỏng vấn)
- The Apple Platform Security — boot process
- MatthewPierson: Divise, PyBoot, Ramiel; dualbootfun.github.io; nyansatan dualboot docs
- LukeZGD/Legacy-iOS-Kit wiki + status gist (2026-11-29); Olsro/Legacy-iOS-Kit README
- KiwiOnGit/Skeuse, RosemGuy/Sundance (ios6-iphone5s), Dani-error/n0ir
- reddit r/LegacyJailbreak "iOS 6 on iPhone 5S" (2026-12), "Downgrade and dualboot status" (LukeZGD)
- checkra.in FAQ; unc0ver.dev; tihmstar/doubleH3lix; dora2ios/p0insettia; LukeZGD/p0insettia-plus
