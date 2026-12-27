# Black hole short · 56 s vertical (1080×1920, 30 fps)

`out/black-hole-short-watermarked.mp4` is the version to upload; `out/black-hole-short.mp4` is the clean one. Everything is made in code: PS2-style low-poly 3D (rendered at 360×640, then enlarged), a black hole drawn by bending light rays, and synthesised music and effects.

| File | What |
|---|---|
| `film.html`, `kit.js` | The film: shots, sets, characters, sky, captions |
| `voice.py` | Script and narration (Kokoro-82M, Apache-2.0) → `audio/voice.wav`, `audio/timing.json`. Every shot is timed from that file |
| `audio.py` | Music, sound effects and mix → `out/mix.wav` |
| `render.mjs` | `node render.mjs` renders both MP4s; `--frames 0,60` renders single frames |
| `YOUTUBE.md` | Title, description, sources |

Rebuild: `python3 voice.py <kokoro-v1.0.onnx> <voices-v1.0.bin>` (needs `kokoro-onnx`, `soundfile`), `python3 audio.py`, `node render.mjs`.
three.js comes from `../vendor`. Font: Chakra Petch (OFL, `fonts/OFL.txt`).
