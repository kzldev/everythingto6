"""Pull single files out of remote IPSWs: fetch.py OUTDIR"""
import sys, os, re
from remotezip import RemoteZip
out=sys.argv[1]
SE="http://appldnld.apple.com/ios10.2.1/031-96769-20170112-61558B4E-D81D-11E6-9610-F301D55B5B9D/iPhoneSE_10.2.1_14D27_Restore.ipsw"
S5="http://appldnld.apple.com/ios10.2.1/031-96807-20170112-6155686C-D81D-11E6-BDB8-FB01D55B5B9D/iPhone_4.0_64bit_10.2.1_14D27_Restore.ipsw"
for tag,url,pat in(("n69",SE,r"kernelcache\.release\.n69$"),
                   ("n51",S5,r"(kernelcache|DeviceTree\.n51|iBSS.*RELEASE|iBEC.*RELEASE|BuildManifest)")):
    print("open", tag, url, flush=True)
    with RemoteZip(url) as z:
        for i in z.infolist():
            if re.search(pat,i.filename):
                p=os.path.join(out,tag+"_"+os.path.basename(i.filename))
                print(f"get  {os.path.basename(p)} {i.file_size/1048576:.1f} MB", flush=True)
                open(p,"wb").write(z.read(i)); print("saved",p,i.file_size, flush=True)
