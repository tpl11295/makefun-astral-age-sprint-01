"""Entry point for the Astral Age Sprint bounty (program/v1).

Runs in make.fun's sandbox (Python 3.13, standard library only, no
network): copies the sheet of stills from this video, keyframes.jpg,
to /output/entry.png and prints that path.
"""
import os
import shutil

out = os.path.join(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"), "entry.png")
shutil.copyfile(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "keyframes.jpg"),
    out,
)
print(out)
