# Look test: the more detailed PS2 style
- `kit2.js`: detailed characters and materials. Drop-in replacement for `../blackhole-short/kit.js` (same poses, same calls)
- `make.py`: turns `../tunnel-short/film.html` into `film.html` with the new look. `FACES=1 python3 make.py` also writes `faces.html`, the hairstyle choices A, B, C (`style` in `Char`)
- `render.mjs`: needs `out/mix.wav` (copy it from `../tunnel-short/out/`)
