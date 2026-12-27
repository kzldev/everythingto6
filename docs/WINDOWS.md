# Windows

Windows is **not supported natively**. The port's scripts are bash and use libusb, usbmuxd and a checkm8 exploit (gaster) that needs precise USB timing; all of those are Unix-only.

## The WSL2 route (experimental)

Windows 11 + WSL2 (Ubuntu) can run the Linux side, but the phone has to be handed to WSL over USB:

```powershell
winget install usbipd
usbipd list                      # find the Apple bus id (VID 05ac, in DFU: 05ac:1227)
usbipd bind --busid <x-y>
usbipd attach --wsl --busid <x-y>
```

Inside WSL: install the Linux packages (see TUTORIAL.md) and run `./launch.sh` (WSLg shows the Tk window on Windows 11).

Known problems:

- The phone re-enumerates several times during a boot (DFU → Recovery → ramdisk). Every re-enumeration can drop the usbipd attachment and change the bus id; re-attach and retry.
- USB timing for checkm8 (gaster) often misses through usbipd.
- Keep the repository on the Linux file system (`~/ios6-iphone5s`), never on `/mnt/c`.

Do not rely on this for a first install: a Mac or a Linux PC remains the supported way.
