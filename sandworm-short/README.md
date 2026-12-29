# Could a giant sandworm from Dune be real? (Noodle Physics, episode 5)
1080×1920. Everything is made in code; the worm is our own design and characters come from `../blackhole-short/kit.js`.
- `record.py`: the voices, Kokoro-82M (Apache-2.0, runs locally): af_heart, am_puck, am_michael, as in the first episodes, with emotion shaped inside the model (pitch range, stressed words, line endings). Takes are in `audio/takes/`
- `voice.py`: trims the pauses and joins the lines → `audio/voice.wav` + `audio/timing.json`, which times every shot
- `audio.py`: music and sound effects → `out/mix.wav`
- `film.html`: sets, shots, captions (open through a local web server and click to play)
- `render.mjs`: `node render.mjs` → both MP4s in `out/`; `--frames 0,60` → stills
- `POSTS.md`: titles, descriptions, hashtags. `covers/`: thumbnail and Reel cover
