"""Measure kick-probe WAVs at their original sample levels with Python and NumPy."""

import argparse
import hashlib
import struct
import sys
import wave
from pathlib import Path

import numpy as np


RATE = 48000
HIT_FRAMES = RATE * 3 // 5
BAR_FRAMES = RATE * 8 // 5
HITS = (
    "hit_kick_80",
    "hit_open_hat_80",
    "hit_closed_hat_80",
    "hit_bass_80_midi33",
    "hit_bass_80_midi69",
)
PATTERNS = (
    "A_defaults_80",
    "A_solo_kick",
    "A_solo_open_hat",
    "A_solo_closed_hat",
    "A_solo_bass",
    "A_kick127_other30",
    "A_kick127_other38",
    "A_kick127_other45",
)
MIXES = (PATTERNS[0], *PATTERNS[-3:])
BANDS = ((20, 80), (80, 250), (250, 1000), (1000, 3000), (3000, 12000))


def db(amplitude):
    return 20 * np.log10(np.maximum(1e-15, amplitude))


def rms(audio):
    return np.sqrt(np.mean(np.square(audio)))


def read_float(path):
    data = path.read_bytes()
    if data[:12] != struct.pack("<4sI4s", b"RIFF", len(data) - 8, b"WAVE"):
        raise ValueError(f"{path}: invalid RIFF header")
    if data[12:36] != struct.pack("<4sIHHIIHH", b"fmt ", 16, 3, 1, RATE, RATE * 4, 4, 32):
        raise ValueError(f"{path}: expected mono IEEE Float32 at {RATE} Hz")
    fact, size, frames, tag, count = struct.unpack_from("<4sII4sI", data, 36)
    if (fact, size, tag, count, len(data)) != (
        b"fact", 4, b"data", frames * 4, 56 + count
    ):
        raise ValueError(f"{path}: invalid Float32 WAV payload")
    return np.frombuffer(data, dtype="<f4", count=frames, offset=56).astype(np.float64)


def read_pcm24(path):
    with wave.open(str(path), "rb") as wav:
        if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) != (1, 3, RATE):
            raise ValueError(f"{path}: expected mono PCM24 at {RATE} Hz")
        raw = np.frombuffer(wav.readframes(wav.getnframes()), dtype=np.uint8).reshape(-1, 3)
    unsigned = raw.astype(np.int32) @ np.array([1, 256, 65536], dtype=np.int32)
    return ((unsigned ^ 0x800000) - 0x800000) / 8388608.0


def load(folder, tube):
    audio = {}
    for name in (*HITS, *PATTERNS):
        frames = HIT_FRAMES if name in HITS else 2 * BAR_FRAMES
        for stage in ("pre_tube", "tube0", f"tube{tube}"):
            path = folder / f"{name}_{stage}.wav"
            samples = read_float(path) if stage == "pre_tube" else read_pcm24(path)
            if len(samples) != frames or not np.isfinite(samples).all() or not np.any(samples):
                raise ValueError(f"{path}: wrong frame count, non-finite samples or silence")
            audio[name, stage] = samples
    return audio


def spectrum(audio, window=None):
    """Return one-sided bin powers, corrected for window mean-square gain."""
    taper = 1 if window is None else window
    power = np.square(np.abs(np.fft.rfft(audio * taper))) / (len(audio)**2 * np.mean(taper**2))
    power[1:-1] *= 2
    return np.fft.rfftfreq(len(audio), 1 / RATE), power


def band_levels(audio):
    hz, power = spectrum(audio)
    return [db(np.sqrt(power[(hz >= low) & (hz < high)].sum())) for low, high in BANDS]


def harmonic_levels(audio, midi):
    steady = audio[75 * RATE // 1000:375 * RATE // 1000]
    hz, power = spectrum(steady, np.hanning(len(steady)))
    fundamental = 440 * 2**((midi - 69) / 12)
    return [
        db(np.sqrt(power[np.abs(hz - fundamental * partial) <= 2 * hz[1]].sum()))
        for partial in range(1, 7)
    ]


def levels(audio):
    return db(np.max(np.abs(audio))), db(rms(audio))


def vector(values):
    return " ".join(f"{value:+7.2f}" for value in values)


def describe(folder, renders, tube):
    print(f"\n{folder.resolve()}")
    print("All levels dBFS. Positive headroom is distance below sample full scale.")
    print("Pre-tube float is before the shared nonlinear stage and trim. Tube 0 still uses that stage.")
    print("Peaks cover the whole clip. Bands use 0-400 ms for hits and bar 2 for Pattern A.")
    print("Band ranges in Hz:", " ".join(f"{low}-{high}" for low, high in BANDS))
    print(f"{'case':25} {'stage':9} {'peak':>8} {'headroom':>8} {'clip RMS':>8}  band RMS")
    for (name, stage), audio in renders.items():
        peak, overall = levels(audio)
        portion = audio[:400 * RATE // 1000] if name in HITS else audio[BAR_FRAMES:]
        print(f"{name:25} {stage:9} {peak:+8.2f} {-peak:+8.2f} {overall:+8.2f}  "
              f"{vector(band_levels(portion))}")

    print("\nSame-trigger level-80 hit windows (dBFS RMS, each starts at the same sample).")
    print(f"{'case':25} {'stage':9}    0-30 ms  30-200 ms   0-400 ms")
    for name in HITS:
        for stage in ("pre_tube", "tube0", f"tube{tube}"):
            audio = renders[name, stage]
            windows = (audio[:1440], audio[1440:9600], audio[:19200])
            print(f"{name:25} {stage:9}    {vector(db(rms(samples)) for samples in windows)}")

    print("\nBass harmonics H1-H6 (dBFS RMS, Hann window from 75 to 375 ms).")
    for stage in ("pre_tube", "tube0", f"tube{tube}"):
        for midi, name in ((33, HITS[3]), (69, HITS[4])):
            print(f"{name:25} {stage:9}    {vector(harmonic_levels(renders[name, stage], midi))}")
        low = renders[HITS[3], stage][3600:18000]
        high = renders[HITS[4], stage][3600:18000]
        print(f"MIDI 33 minus 69 steady RMS at {stage}: {db(rms(low)) - db(rms(high)):+.2f} dB")

    dry_mix = renders["A_defaults_80", "pre_tube"]
    dry_solos = sum(renders[name, "pre_tube"] for name in PATTERNS[1:5])
    print(f"\nDefault dry mix reconstruction max error: {np.max(np.abs(dry_mix - dry_solos)):.3g}")
    print("Mix headroom at trim 0 (sample peaks projected from the linear -12 dB trim).")
    for name in MIXES:
        for stage in ("tube0", f"tube{tube}"):
            peak, _ = levels(renders[name, stage])
            print(f"{name:25} {stage:9} {-12 - peak:+.2f} dB")


def compare(original, candidate):
    print("\nCandidate minus reference, dB. Band windows match the per-render tables.")
    print(f"{'case':25} {'stage':9}    peak     RMS     band RMS")
    unchanged = []
    for key, before in original.items():
        after = candidate[key]
        if np.array_equal(before, after):
            unchanged.append("/".join(key))
            continue
        name, stage = key
        delta = np.subtract(levels(after), levels(before))
        window = slice(0, 19200) if name in HITS else slice(BAR_FRAMES, None)
        bands = np.subtract(band_levels(after[window]), band_levels(before[window]))
        print(f"{name:25} {stage:9} {vector(delta)}  {vector(bands)}")
    print(f"Sample-identical files ({len(unchanged)}/{len(original)}): {', '.join(unchanged)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--tube", type=int, default=15, help="Positive tube setting used in the render")
    parser.add_argument("--compare", type=Path, help="Candidate render folder with the same tube setting")
    args = parser.parse_args()
    if not 1 <= args.tube <= 100:
        parser.error("--tube must be in 1..100")
    script_sha = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    print(f"measure_kick.py SHA256 {script_sha} | Python {sys.version.split()[0]} | NumPy {np.__version__}")
    original = load(args.folder, args.tube)
    describe(args.folder, original, args.tube)
    if args.compare:
        candidate = load(args.compare, args.tube)
        describe(args.compare, candidate, args.tube)
        compare(original, candidate)


if __name__ == "__main__":
    main()
