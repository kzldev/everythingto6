#!/bin/bash
# Download the three Apple firmware files into ipsw/ (nothing else needs them once they are there).
set -euo pipefail
cd "$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p ipsw
get() {
  [ -s "ipsw/$1" ] && { echo "have $1"; return 0; }
  echo "downloading $1"
  curl -fL --retry 3 --progress-bar -o "ipsw/$1.part" "$2" && mv "ipsw/$1.part" "ipsw/$1"
}
get iPhone5,1_6.1.4_10B350.ipsw https://secure-appldnld.apple.com/iOS6.1/091-3403.20130502.Xerz1/iPhone5,1_6.1.4_10B350_Restore.ipsw
get iPhone6,1_10.2.1_14D27.ipsw http://appldnld.apple.com/ios10.2.1/031-96807-20170112-6155686C-D81D-11E6-BDB8-FB01D55B5B9D/iPhone_4.0_64bit_10.2.1_14D27_Restore.ipsw
get iPhone8,4_10.2.1_14D27.ipsw http://appldnld.apple.com/ios10.2.1/031-96769-20170112-61558B4E-D81D-11E6-9610-F301D55B5B9D/iPhoneSE_10.2.1_14D27_Restore.ipsw
ls -l ipsw/*.ipsw
