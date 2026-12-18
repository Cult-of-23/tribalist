"""Check both device-loss exports for the diagnostic version used to create them."""
import sys
from pathlib import Path
found=[]
for f in ["Timing-loss.txt","Timing-restart.txt"]:
    first=(Path(sys.argv[1])/f).read_text(encoding="utf-8-sig").splitlines()[0]
    print(f,first)
    found.append(first.startswith("Tribalist 0.4.0 / Esoteric Devices"))
assert all(found)
print("PASS loss and reconnect export labels")
