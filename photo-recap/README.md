# "my 2026" photo recap

An infinite zoom-out photo dump, styled after an Instagram "2026 recap in photos" reel. Each photo shrinks into a small inset while the next opens up around it, and a fixed Courier "my 2026" title sits in the middle.

1. Put the photos in `photos/` in the order you want (`01.jpg`, `02.jpg`, …). Any size works: each is centre-cropped.
2. `python3 recap.py` → `out/my-2026.mp4`

**Faces stay clear:** each inset is placed where it covers no face in the photo behind it. Faces are found with OpenCV's YuNet detector (`models/yunet.onnx`, MIT; needs `pip install opencv-python-headless`), and each face box gets padding for hair and chin. If nowhere is free, the inset shrinks until it fits. `--no-faces` turns this off.

Stop-motion look (on by default, like the reference): `--anim-fps 10` (picture changes 10×/s; `0` = smooth), `--snap 0.7` (share of each step spent zooming before it holds), `--jitter 0.006` (hand-held shake; `0` = off).

Options: `--size 1080x900` (the reference's wide frame; the default is `1080x1920`), `--step 1.0` (seconds per photo), `--inset 0.3`, `--title "my 2026"`, `--audio song.m4a` (`--audio ''` for silent), `--seed` (inset positions), `--stills 1.0,2.5` (PNG frames).

`soundtrack.m4a` is the audio from the reference screen recording. Font: Courier Prime (OFL).
