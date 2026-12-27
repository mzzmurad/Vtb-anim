# What happens if Earth stops spinning? (Noodle Physics, episode 2)
46 s, 1080×1920. Everything is made in code; characters and shaders come from `../blackhole-short/kit.js`.
- `voice.py`: two voices (Kokoro-82M) → `audio/voice.wav` + `audio/timing.json`, which times every shot
- `audio.py`: music and sound effects → `out/mix.wav`
- `film.html`: sets, shots, captions (open through a local web server and click to play)
- `render.mjs`: `node render.mjs` → both MP4s in `out/`; `--frames 0,60` → stills
- `POSTS.md`: titles, descriptions, hashtags. `covers/`: thumbnail and Reel cover
- `data/land.json`: coastlines from Natural Earth via world-atlas (map data public domain, package ISC)
