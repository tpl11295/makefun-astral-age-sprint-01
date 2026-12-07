"""Entry point for the Astral Age Sprint bounty (program/v1).

Runs in make.fun's sandbox (Python 3.13, standard library only, no
network): copies the sheet of stills from this video, keyframes.jpg,
to /output/entry.png and prints that path.
"""
import os
import shutil
import sys

src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "keyframes.jpg")
out = os.path.join(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"), "entry.png")

if not os.path.isfile(src):
    print(f"error: source stills sheet not found: {src}", file=sys.stderr)
    sys.exit(1)
with open(src, "rb") as f:
    magic = f.read(3)
if magic != b"\xff\xd8\xff":
    print(f"error: {src} is not a valid JPEG (bad magic bytes)", file=sys.stderr)
    sys.exit(1)
os.makedirs(os.path.dirname(out), exist_ok=True)
shutil.copyfile(src, out)
src_size = os.path.getsize(src)
dst_size = os.path.getsize(out)
if dst_size != src_size:
    print(
        f"error: copied entry.png is {dst_size} bytes, expected {src_size}",
        file=sys.stderr,
    )
    sys.exit(1)
print(out)
print(f"entry.png: {dst_size} bytes")
