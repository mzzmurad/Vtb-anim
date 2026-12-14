# "my 2026" photo recap

An infinite zoom-out photo dump, styled after an Instagram "2026 recap in photos" reel. Each photo shrinks into a small inset while the next opens up around it, and a fixed Courier "my 2026" title sits in the middle.

1. Put the photos in `photos/` in the order you want (`01.jpg`, `02.jpg`, …). Any size works: each is centre-cropped.
2. `python3 recap.py` → `out/my-2026.mp4`

Options: `--size 1080x1920` (full-screen reel; the default `1080x900` matches the reference), `--step 0.6` (seconds per photo), `--inset 0.3`, `--title "my 2026"`, `--audio song.m4a` (`--audio ''` for silent), `--seed` (inset positions), `--stills 1.0,2.5` (PNG frames).

`soundtrack.m4a` is the audio from the reference screen recording. Font: Courier Prime (OFL).
