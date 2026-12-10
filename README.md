# VTB Bank — Cash loan · 17.1 s vertical (1080×1920)

Working animatic of the motion brief (Nov 18, 2026). The film is drawn in code, frame by frame, so every cue in the brief lands on its exact frame.

| File | What |
|---|---|
| `out/vtb-cash-loan-1080x1920-30fps.mp4` | 17.1 s (15.0 s film + 2.1 s VTB logo sting), H.264, voiceover + soft SFX |
| `footage/worker.mp4` | Oil-worker footage (1280×720, 5 s, ping-pong looped). `render.mjs` extracts it to `footage/frames/` |
| `assets/vtb-logo-sting.mp4` | VTB logo animation appended as the ending (first 2.1 s used) |
| `audio/voiceover.wav` | The voiceover the film is timed to |
| `out/style-frames/scene-*.png` | 5 style frames, 1080×1920, one per scene |
| `film.html` | The film (2D canvas + three.js; `vendor/` holds three.js r170, MIT). Open it in a browser (served over http) to play or scrub it. `?f=120` opens on a frame. Includes a safe-area overlay |
| `render.mjs` | `node render.mjs` renders the MP4 and the stills. Also takes `--stills`, `--frames 0,60,120` and `--prores` (ProRes 422 .mov) |
| `sfx.py` | Soft synthesised SFX mixed under the voiceover |

Preview: `npx serve films/vtb-cash-loan` (or any static server), then open `/film.html`.

## Current cut (v5)
- **Footage:** the worker clip replaces the placeholder: full frame, then the top card, then the portrait tile.
- **Colour:** the client gradient `#0250BF → #67C6FF` is the background throughout, with white tiles on it. The "Sürətli" tile grows into VTB navy `#04378F`, which is the first frame of the logo sting.
- **Type:** VTB Group (Book, Demi Bold, Bold, Extra Bold) for all text and the 3D numerals, set about 1.5% tighter.
- **3D objects:** glossy renders generated with Higgsfield (GPT Image 2.6, high 2K, transparent background), stored in `assets/objects/` as `pct`, `shield`, `coin`, `amount`, `phone`, `pin` and `bolt`. The phone screen shows an application form, not a card, because VTB has no card product here. They animate in 2D with springs, float, tilt and breathe; the "100 000" drops in and the coin rolls in. They replace the hand-built three.js models, which are still in the code but no longer used.
- **"Zaminsiz kredit"** sits on its own white tile like the other conditions.
- **Margins:** every tile sits inside 90 px left/right, 200 px top and 150 px bottom (x 90–990, y 200–1770); only the opening full-bleed shot goes edge to edge. The values are `M_L`, `M_R`, `M_T` and `M_B` in `film.html`, and the safe-area toggle in the preview draws this box.
- **986 card removed:** its voiceover line ("Daha ətraflı məlumat üçün 986…") is dropped too. There is no legal line on screen; add one when VTB legal supplies the text.

| Film time | Voiceover phrase | On screen |
|---|---|---|
| 0.0–6.0 s | Bank VTB-dən səhiyyə işçiləri üçün 9,9%-dən başlayan zaminsiz kredit | Worker, then a card, the audience pill, 9,9%-dən and "Zaminsiz kredit" |
| 6.0–9.2 s | 100 min manata dək məbləği | 3D "100 000", the coin and "AZN-dək nağd kredit" |
| 9.0–15.0 s | VTB.az saytından onlayn və ya ən yaxın filialda sürətli rəsmiləşdir | Grid ticks with the voice, then the legal line; the navy tile expands |
| 15.0–17.1 s | — | VTB logo sting |

### Fonts (not in git)
The repo is public, so the licensed **VTB Group** fonts are git-ignored. Put `VTB55.OTF`, `VTB65.OTF`, `VTB75.OTF` and `VTB95.OTF` in `fonts/vtb/` before rendering.

The voiceover still says **səhiyyə işçiləri**, while the screen says **neft və mədənçıxarma işçilərinə**. Re-record the voiceover line to match.

## Look and motion (v2)
- **Style:** soft app tiles in the manner of the Yandex Pay / Go and WB-bank screens. Each tile has a small header with an icon, a big number or two-line label, and a glossy 3D object cropped at its corner. Tiles use VTB-blue and lavender tints on a light canvas, and the end card is navy.
- **3D:** real 3D objects (three.js, glossy soft plastic with a studio environment): extruded "100 000" numerals, a gold manat coin, a "%" sign, a shield, a calendar and a phone with a VTB app screen.
- **Motion:** spring physics instead of fixed easing curves. Every object keeps floating, swaying and bobbing. Tiles trail each other on the scroll (parallax). Digits fall and flip in, and the coin rolls in. The amount card morphs into its grid slot while the other tiles fly in around it. The checkboxes tick, and the navy tile grows into the end card.
- **Motion blur:** the master averages 4 sub-frames per frame, and 12 on fast moves (`--sub` sets the base count). The browser preview plays without blur.
- **Rendering:** WebGL runs through SwiftShader in headless Chromium. A full render takes about 7 minutes.

## Placeholders to replace
- **Footage**: both shots are illustrated stand-ins. Put `footage/work.jpg` and `footage/portrait.jpg` (9:16) in place and they are used automatically. Moving footage needs a video hookup.
- **Logo**: "VTB" is set in Inter Tight as a stand-in for the logo sting.
- **Colours and type**: these are approximations. Edit `C` in `film.html` to apply the brandbook values.
- **Copy**: the draft Azerbaijani copy sits in `COPY` in `film.html`. The offer figures (100 000 AZN, from 9,9 %, 0 % commission) come from the 4 Sep 2026 vtb.az campaign. Audience line, lockup, headline, tagline and legal all need sign-off.
- **Audio**: replace with the licensed track and SFX.

---

# VTB · Christmas logo reveal · 13.0 s vertical (1080×1920)

| File | What |
|---|---|
| `out/vtb-christmas-1080x1920-30fps.mp4` | The reveal, H.264 with a synthesised guide SFX track (sleigh bells, swishes, logo chime) |
| `out/xmas-style-frames/*.png` | 8 style frames |
| `xmas/xmas.html` | The animation, drawn in code (2D canvas). Serve the folder and open it to play or scrub; `?f=300` opens on a frame |
| `xmas/render.mjs` | `node xmas/render.mjs` renders the MP4 and the stills (about 3.5 min). Also `--frames 0,30` and `--prores` (keeps a ProRes master) |
| `out/vtb-christmas-outro-alpha.mov`, `out/vtb-christmas-outro-logo-alpha.mov` | The 3.4 s outro alone with a transparent background (ProRes 4444 with alpha), for laying over any footage. The first has the brush bands, stars, zips and logo; the second has only the logo. Made with `node xmas/render.mjs --outro-alpha` and not committed, since `*.mov` is git-ignored. Preview in a browser with `xmas.html?alpha` or `?alpha=logo` |
| `out/vtb-christmas-intro-alpha.mov` | The whole film (13.0 s) as ProRes 4444 with alpha. Only the opening snowflake shot is transparent, so the film can sit over your footage and hard-cut out of it at 0.8 s. Made with `node xmas/render.mjs --intro-alpha`, about 250 MB, not committed. The guide SFX is written next to it as `vtb-christmas-sfx.wav` |
| `out/vtb-christmas-intro-snowflake-alpha.mov` + `out/vtb-christmas-after-intro-1080x1920-30fps.mp4` | The same thing in two light pieces: the transparent snowflake shot (0.8 s, `--scene1-alpha`), then the film from the first cut (12.2 s, H.264) |
| `out/vtb-christmas-2260x1610-30fps.mp4` (+ `-after-intro-2260x1610`, `intro-snowflake-alpha-2260x1610.mov`, `xmas-style-frames-2260x1610/`) | The landscape 2260×1610 version. Add `--size 2260x1610` to any render command. The layout (positions and ribbon paths) stretches to fill the frame, while objects keep their true proportions at a uniform scale `K` (about 1.13×). Tall trees are fitted inside the shorter frame. Preview with `xmas.html?size=2260x1610` |
| `xmas/logo/` | The supplied white VTB logo animation (frames 16–60, 1080×130 strip), played 1.5× and centred on the end card |

**Structure**, following the reference's rhythm: 12 flat-illustration scenes, opening on the snowflake shot, with a hard cut every 0.8 s (0–9.6 s), then the end card (9.6–13.0 s). On the end card, navy brush bands sweep in above and below while the VTB logo animation plays in the middle of the frame and lands with a squash. There is no lettering.

**Camera (v5), as in the reference:** every shot opens offset against its direction of travel, rushes to the centre, keeps drifting, then speeds off into a hard cut. The next shot opens offset again. The direction changes per shot (`DIRS`): down, right, left, up and diagonals, with a slight tilt on sideways moves. The offsets are `CAM_X` (470 px) and `CAM_Y` (560 px). There are no wipes. Ribbons whose ends sit off-frame are lengthened automatically so the camera never sees a cut end.

**Colour (v3):** VTB blues lead: the brand gradient `#0250BF → #67C6FF`, plus navy `#04378F`, mid `#2C86DD`, ice `#E6F4FF` and white. Accents appear only in small doses: teal `#82CDC1`, mustard `#EEC459`, coral `#EB6B50` and pink `#DB5187`. They show up on a gift, a star, berries, a ribbon and the confetti. Plum `#621F5D` is in `C` but unused. Its swatch is labelled `#28abe2`, but the swatch itself is plum. The end card sits on the VTB gradient with navy brush bands.

**Look (v2, painterly):** flat shapes, saturated colour fields and dry-brush streak textures, rendered through a painterly pass: an SVG displacement filter that "boils" the edges (it changes every pose), bristle brush strokes in soft-light, and paper grain in multiply (`post()` in `xmas.html`).

**Motion (v2, choppy):** poses are held for 2–3 frames (animated at 12 fps, `STEP`) and there is no motion blur. Everything has squash and stretch: `ss()` for pop-ins and `ssMove()` for drops and landings. A small shake runs on each cut, streaking stars zip through each shot, and the logo bounces when it lands.

To change: colours in `C`, the scene list in `SCENES`, and the end card in `endCard()`.
