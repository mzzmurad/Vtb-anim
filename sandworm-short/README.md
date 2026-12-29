# Could a giant sandworm from Dune be real? (Noodle Physics, episode 5)
1080×1920. Everything is made in code; the worm is our own design and characters come from `../blackhole-short/kit.js`.
- `record.py`: the voices, with acting cues (Chatterbox Turbo, MIT). They are volunteers from the Unmute Voice Donation Project (CC0, recorded for voice cloning). Chosen takes are in `audio/takes/`
- `voice.py`: trims the pauses and adds a light 8% tempo push → `audio/voice.wav` + `audio/timing.json`, which times every shot
- `audio.py`: music and sound effects → `out/mix.wav`
- `film.html`: sets, shots, captions (open through a local web server and click to play)
- `render.mjs`: `node render.mjs` → both MP4s in `out/`; `--frames 0,60` → stills
- `POSTS.md`: titles, descriptions, hashtags. `covers/`: thumbnail and Reel cover
