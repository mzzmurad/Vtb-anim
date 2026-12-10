// Renders xmas.html frame by frame with headless Chromium and encodes it with ffmpeg.
//
//   node xmas/render.mjs                 → out/vtb-christmas-1080x1920-30fps.mp4 (+ style frames)
//   node xmas/render.mjs --frames 0,30   → just those frames as PNGs in out/check/
//   add --size 2260x1610 to any of these for another frame size (landscape layout); file names get that size
//   node xmas/render.mjs --prores        → also a ProRes 422 HQ master .mov (large; not committed)
//   node xmas/render.mjs --outro-alpha   → the outro only, transparent background, as ProRes 4444 with alpha:
//                                          out/vtb-christmas-outro-alpha.mov (bands, stars and logo)
//                                          out/vtb-christmas-outro-logo-alpha.mov (logo only)
//   node xmas/render.mjs --scene1-alpha  → the opening snowflake shot only, transparent: out/vtb-christmas-intro-snowflake-alpha.mov
//   node xmas/render.mjs --intro-alpha   → the whole film with a transparent opening shot (ProRes 4444): out/vtb-christmas-intro-alpha.mov
import { createRequire } from "node:module";
const { chromium } = createRequire(import.meta.url)("playwright");
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { spawn, execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const DIR = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.join(DIR, "..", "out");
const args = process.argv.slice(2);
const arg = f => { const i = args.indexOf(f); return i >= 0 ? args[i + 1] : null; };
const SIZE = arg("--size") || "1080x1920", TAG = SIZE === "1080x1920" ? "" : `-${SIZE}`;
const [VW, VH] = SIZE.split("x").map(Number);
const STILLS = { "01-snowflake": 14, "02-baubles": 38, "04-tree": 86, "05-bauble": 110, "08-giant-snowflake": 182, "10-hanging": 230, "12-sand": 280, "13-logo": 316, "14-endcard": 385 };

const MIME = { ".html": "text/html", ".woff2": "font/woff2", ".png": "image/png", ".js": "text/javascript" };
const server = http.createServer((req, res) => {
  const p = path.join(DIR, decodeURIComponent(new URL(req.url, "http://x").pathname));
  if (!p.startsWith(DIR) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { "content-type": MIME[path.extname(p)] || "application/octet-stream" });
  fs.createReadStream(p).pipe(res);
});
await new Promise(r => server.listen(0, "127.0.0.1", r));
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: VW, height: VH }, deviceScaleFactor: 1 });
page.on("pageerror", e => { console.error("page error:", e.message); process.exitCode = 1; });
page.on("console", m => { if (m.type() === "error") console.error("console:", m.text()); });
await page.goto(`http://127.0.0.1:${server.address().port}/xmas.html?render&size=${SIZE}`);
await page.waitForFunction(() => window.filmReady);
await page.evaluate(() => window.filmReady);
const { FRAMES, FPS } = await page.evaluate(() => ({ FRAMES: window.FILM.FRAMES, FPS: window.FILM.FPS }));

const grab = async f => Buffer.from(await page.evaluate(f => {
  window.FILM.renderFrame(f); return document.getElementById("c").toDataURL("image/png").split(",")[1];
}, f), "base64");

if (args.includes("--intro-alpha")) {
  await page.evaluate(() => window.FILM.setIntroAlpha(true));
  const mov = path.join(OUT, `vtb-christmas-intro-alpha${TAG}.mov`);
  const ff = spawn("ffmpeg", ["-y", "-loglevel", "error", "-framerate", String(FPS), "-f", "image2pipe", "-c:v", "png", "-i", "-",
    "-c:v", "prores_ks", "-profile:v", "4", "-pix_fmt", "yuva444p10le", "-alpha_bits", "16", "-qscale:v", "13", "-vendor", "apl0", mov], { stdio: ["pipe", "inherit", "inherit"] });
  for (let f = 0; f < FRAMES; f++) { const buf = await grab(f); if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once("drain", r)); }
  ff.stdin.end(); await new Promise(r => ff.on("close", r));
  await page.evaluate(() => window.FILM.setIntroAlpha(false));
  // the guide SFX as a separate file, to lay under it in the edit
  const wav = path.join(OUT, "vtb-christmas-sfx.wav");
  execFileSync("python3", ["-I", path.join(DIR, "sfx.py"), wav, String(FRAMES / FPS)], { stdio: "inherit" });
  console.log("wrote", mov, "and", wav);
} else if (args.includes("--scene1-alpha")) {
  // scene 1 (striped baubles + navy ribbon, 0.8 s) with a transparent background
  await page.evaluate(() => window.FILM.setAlpha("full"));
  const mov = path.join(OUT, `vtb-christmas-intro-snowflake-alpha${TAG}.mov`);
  const ff = spawn("ffmpeg", ["-y", "-loglevel", "error", "-framerate", String(FPS), "-f", "image2pipe", "-c:v", "png", "-i", "-",
    "-c:v", "prores_ks", "-profile:v", "4", "-pix_fmt", "yuva444p10le", "-alpha_bits", "16", "-vendor", "apl0", mov], { stdio: ["pipe", "inherit", "inherit"] });
  for (let f = 0; f < 24; f++) { const buf = await grab(f); if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once("drain", r)); }
  ff.stdin.end(); await new Promise(r => ff.on("close", r));
  await page.evaluate(() => window.FILM.setAlpha(""));
  console.log("wrote", mov);
} else if (args.includes("--outro-alpha")) {
  const { MONTAGE, END_LEN } = await page.evaluate(() => window.FILM);
  for (const [mode, name] of [["full", `vtb-christmas-outro-alpha${TAG}`], ["logo", `vtb-christmas-outro-logo-alpha${TAG}`]]) {
    await page.evaluate(m => window.FILM.setAlpha(m), mode);
    const mov = path.join(OUT, `${name}.mov`);
    const ff = spawn("ffmpeg", ["-y", "-loglevel", "error", "-framerate", String(FPS), "-f", "image2pipe", "-c:v", "png", "-i", "-",
      "-c:v", "prores_ks", "-profile:v", "4", "-pix_fmt", "yuva444p10le", "-alpha_bits", "16", "-vendor", "apl0", mov], { stdio: ["pipe", "inherit", "inherit"] });
    for (let f = MONTAGE; f < MONTAGE + END_LEN; f++) {
      const buf = await grab(f);
      if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once("drain", r));
    }
    ff.stdin.end(); await new Promise(r => ff.on("close", r));
    console.log("wrote", mov);
  }
  await page.evaluate(() => window.FILM.setAlpha(""));
} else if (arg("--frames")) {
  const dir = path.join(OUT, "check"); fs.mkdirSync(dir, { recursive: true });
  for (const f of arg("--frames").split(",").map(Number)) fs.writeFileSync(path.join(dir, `x${String(f).padStart(3, "0")}${TAG}.png`), await grab(f));
} else {
  const sdir = path.join(OUT, `xmas-style-frames${TAG}`); fs.mkdirSync(sdir, { recursive: true });
  for (const [name, f] of Object.entries(STILLS)) fs.writeFileSync(path.join(sdir, `${name}.png`), await grab(f));
  const mov = path.join(OUT, `vtb-christmas-master${TAG}.mov`);
  const ff = spawn("ffmpeg", ["-y", "-loglevel", "error", "-framerate", String(FPS), "-f", "image2pipe", "-c:v", "png", "-i", "-",
    "-c:v", "prores_ks", "-profile:v", "3", "-pix_fmt", "yuv422p10le", mov], { stdio: ["pipe", "inherit", "inherit"] });
  for (let f = 0; f < FRAMES; f++) {
    const buf = await grab(f);
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once("drain", r));
    if (f % 30 === 0) console.log(`frame ${f}/${FRAMES}`);
  }
  ff.stdin.end(); await new Promise(r => ff.on("close", r));
  const wav = path.join(OUT, "xmas-sfx.wav");
  execFileSync("python3", ["-I", path.join(DIR, "sfx.py"), wav, String(FRAMES / FPS)], { stdio: "inherit" });
  const mp4 = path.join(OUT, `vtb-christmas-${SIZE}-30fps.mp4`);
  execFileSync("ffmpeg", ["-y", "-loglevel", "error", "-i", mov, "-i", wav, "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-pix_fmt", "yuv420p",
    "-movflags", "+faststart", "-c:a", "aac", "-b:a", "192k", "-shortest", mp4], { stdio: "inherit" });
  fs.unlinkSync(wav);
  if (!args.includes("--prores")) fs.unlinkSync(mov);
  console.log("wrote", mp4);
}
await browser.close(); server.close();
