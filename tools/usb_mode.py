"""Bounded USB mode observation for the existing iPhone 5s install/boot flow."""
import re
import subprocess
import sys
import time


def matches(output, wanted):
    # Match only generic hardware identity and mode; never print or save the raw query.
    mode = re.search(r"^MODE:\s*(DFU|Recovery)\s*$", output, re.I | re.M)
    model = re.search(r"^MODEL:\s*n51ap\s*$", output, re.I | re.M)
    cpid = re.search(r"^CPID:\s*0x8960\s*$", output, re.I | re.M)
    if not (mode and model and cpid):
        return False
    if wanted.lower() == "pwndfu":
        # Legacy iOS Kit checks the PWND field; never accept plain DFU
        # or print the raw response (it includes device-specific values).
        return bool(mode.group(1).upper() == "DFU" and re.search(r"^PWND:\s*\S+", output, re.I | re.M))
    return wanted == "any" or mode.group(1).lower() == wanted.lower()


def wait(irecovery, wanted, seconds):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        try:
            timeout = max(0.1, min(4, deadline - time.monotonic()))
            proc = subprocess.run([irecovery, "-q"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                  text=True, timeout=timeout)
            if proc.returncode == 0 and matches(proc.stdout, wanted):
                return True
        except (OSError, subprocess.TimeoutExpired):
            pass
        time.sleep(min(0.5, max(0, deadline - time.monotonic())))
    return False


if __name__ == "__main__":
    sys.exit(0 if wait(sys.argv[1], sys.argv[2], float(sys.argv[3])) else 1)
