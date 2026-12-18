"""Independent PCM-level checks on the legacy renders and optional Virtualtribe demos.

Run from the project root with Python 3 and numpy. No device or playback required.
"""
from pathlib import Path
import hashlib
import sys
import wave
import numpy as np


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def db(amplitude):
    return 20 * np.log10(np.maximum(1e-12, amplitude))


def stereo24(path, frames):
    with wave.open(str(path), "rb") as wav:
        assert wav.getparams()[:4] == (2, 3, 48000, frames), wav.getparams()
        b = np.frombuffer(wav.readframes(frames), dtype=np.uint8).reshape((-1, 2, 3))
    n = b.astype(np.int32) @ np.array([1, 256, 65536], dtype=np.int32)
    n = ((n ^ 0x800000) - 0x800000) / 8388608.0
    assert len(n) == frames and np.isfinite(n).all()
    assert np.max(np.abs(n)) < 0.999999
    assert np.array_equal(n[:, 0], n[:, 1]), "Centered examples should match across channels"
    return n[:, 0]


def rms(data, axis=None):
    return np.sqrt(np.mean(data * data, axis=axis))


print("Script", sha(Path(__file__)), "Python", sys.version.split()[0], "numpy", np.__version__)
folder = Path(sys.argv[1])
renders = {}
for name, bars in (("Relay", 16), ("Ride", 8), ("Heavy", 8), ("Bass-dry", 4), ("Bass-main", 4)):
    path = folder / (name + ".wav")
    audio = stereo24(path, bars * 76800)
    renders[name] = audio
    levels = db(rms(audio.reshape((bars, -1)), axis=1))
    print(path.name, sha(path), "48 kHz PCM24 L=R", len(audio) / 48000, "s",
          "peak {:.3f} dBFS rms {:.3f} dBFS quietest bar {:.3f} dBFS".format(
              db(np.max(np.abs(audio))), db(rms(audio)), np.min(levels)))
    assert np.min(levels) > -60 and db(np.max(np.abs(audio))) < -3

# At 150 BPM a quarter lasts 19200 samples. Compare identical early kick windows.
bar = 76800
x = renders["Heavy"]
for i in [0, 1]:
    hits = np.array([rms(x[i * bar + 19200 * j:i * bar + 19200 * j + 4800]) for j in range(4)])
    contrast = db((hits[0] + hits[2]) / (hits[1] + hits[3]))
    print("Heavy bar", i + 1, "odd vs even kick energy {:.3f} dB".format(contrast))
    assert abs(contrast) < .25 if not i else contrast > 2
# These two passes use the same notes, with a different bus drive halfway.
for name in ("Bass-dry", "Bass-main"):
    x = renders[name]
    a, b = np.split(x, 2)
    # First bar contains startup. Compare corresponding second bars.
    delta = db(rms(b[bar:]) / rms(a[bar:]))
    print(name, "two-pass RMS change {:.3f} dB".format(delta))
    assert abs(delta) < .01 if name == "Bass-dry" else delta > 1
print("PASS: file structure, lengths, channels, audio levels, accents and pre/post output contrast.")

# Supplying the four-part checks folder enables the additional v2 gates.
if len(sys.argv)>2:
    prior=Path(sys.argv[2])
    now=folder.parent / "checks"
    for artifact in ("Legacy.f32","Legacy-events.txt"):
        before,after=prior/artifact,now/artifact
        print("Legacy",artifact,sha(before),sha(after))
        if artifact.endswith(".f32"):
            orig,new=(np.fromfile(path,dtype="<f4") for path in (before,after))
            assert orig.size==new.size==1768320
            error=np.max(np.abs(orig-new))
            print("Cross-version samples",orig.size,"max abs error",error)
            assert error<=1.e-6
        else:
            assert before.read_bytes()==after.read_bytes(), "legacy event difference"
    for name in renders:
        matched=sha(folder/(name+".wav"))==sha(Path("reference/Audio")/(name+".wav"))
        print("CP1 WAV byte-identical",name,matched)
        assert matched
    for name,bars in (("Response",10),("Kick-Body-AB",8)):
        path=folder/(name+".wav")
        x=stereo24(path,bars*bar)
        print(name,sha(path),"peak",round(float(db(abs(x).max())),3),"dBFS",x.size/48000,"s")
        assert np.min(db(rms(x.reshape(bars,-1),axis=1)))>-60 and db(abs(x).max())<-3
        assert x[-1]==0.
        if name=="Kick-Body-AB":
            a,b,c,d=x.reshape(4,-1)
            assert np.array_equal(a,c) and np.array_equal(b,d) and not np.array_equal(a,b)
            print("Kick compare RMS difference",round(float(db(rms(b)/rms(a))),3),"dB")
    for session in ("Response", "Kick-Body-AB", "Copy-Blank", "Copy-Night-Relay", "Copy-Performed"):
        x=(now/(session+".emxstudy")).read_bytes()
        assert len(x)==9812 and x[:8]==b"EIX1"+(3).to_bytes(4,"little")
        print(session,"schema 3 bytes",len(x))
    print("PASS: CP1 compatibility, exact events, v2 demos and comparison.")
