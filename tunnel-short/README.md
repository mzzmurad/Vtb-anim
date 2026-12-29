# What if you fell through the Earth? (Noodle Physics, episode 6)
1080×1920. Everything is made in code; characters come from `../blackhole-short/kit.js`, the land map from `../spin-short/data/`.
- `record.py`: the voices, Kokoro-82M (Apache-2.0, runs locally): af_heart, am_puck, am_michael, with emotion shaped inside the model. Takes are in `audio/takes/`
- `voice.py`: trims the pauses and joins the lines → `audio/voice.wav` + `audio/timing.json`, which times every shot
- `audio.py`: music and sound effects → `out/mix.wav`
- `film.html`: sets, shots, captions (open through a local web server and click to play)
- `render.mjs`: `node render.mjs` → both MP4s in `out/`; `--frames 0,60` → stills
- `POSTS.md`: titles, descriptions, hashtags. `covers/`: thumbnail and Reel cover. `stories/`: Instagram stories

Top speed: integrating the standard PREM density model gives 9.9 km/s (35,700 km/h) at the center and 38 minutes for the trip, matching the published 38 min 11 s.
