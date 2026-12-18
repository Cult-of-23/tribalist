"""Confirm the accepted renders and a new stereo performance on a staged build."""
from pathlib import Path
import hashlib,sys,wave
import numpy as np
stage=Path(sys.argv[1])
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()
for row in Path("reference/V2.sha256").read_text("ascii").splitlines():
    digest,name=row.split("  ")
    current=sha(stage/name)
    print("0.2.0",name,"byte-identical",current==digest,current)
    assert current==digest
clip=stage/'Audio'/'After-16-Live.wav'
with wave.open(str(clip)) as w:
    assert w.getparams()[:4]==(2,3,48000,16*76800)
    u=np.frombuffer(w.readframes(w.getnframes()),dtype=np.uint8).reshape((-1,2,3))
    n=u.astype(np.int32)@np.array([1,256,65536],dtype=np.int32)
    y=((n^0x800000)-0x800000)/8388608.
    assert np.abs(y).max()<.88 and np.all(y[-1]==0)
    side=np.sqrt(np.mean((y[:,1]-y[:,0])**2))
    bars=np.sqrt(np.mean(y.reshape(16,-1)**2,axis=1))
    print(clip,sha(clip),"side RMS",side,"bar RMS",bars)
    assert side>0.00001 and bars.min()>0.001
print("PASS: v2 reference WAV and event identity, 16-bar v3 demo, stereo, levels and length")
