# What if you took your helmet off in space? (Noodle Physics, episode 4)
57 s, 1080×1920. Everything is made in code; characters come from `../blackhole-short/kit.js`.
- `record.py`: records the narrator (female) and two bros (male) with acting directions, Qwen3-TTS (Apache-2.0, runs locally); chosen takes are in `audio/takes/`
- `voice.py`: cuts the takes into lines → `audio/voice.wav` + `audio/timing.json`, which times every shot
- `audio.py`: music and sound effects → `out/mix.wav`
- `film.html`: sets, shots, captions (open through a local web server and click to play)
- `render.mjs`: `node render.mjs` → both MP4s in `out/`; `--frames 0,60` → stills
- `POSTS.md`: titles, descriptions, hashtags. `covers/`: thumbnail and Reel cover
