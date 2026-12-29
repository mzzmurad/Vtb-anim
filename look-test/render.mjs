// node render.mjs                → out/fall-through-earth.mp4 + -watermarked.mp4 (run audio.py first)
// node render.mjs --frames 0,60  → those frames as JPGs in out/check/
import { createRequire } from "node:module";
const { chromium } = createRequire(import.meta.url)("playwright");
import http from "node:http"; import fs from "node:fs"; import path from "node:path"; import os from "node:os";
import { execFile } from "node:child_process"; import { fileURLToPath } from "node:url";
const DIR = path.dirname(fileURLToPath(import.meta.url)), ROOT = path.dirname(DIR), OUT = path.join(DIR, "out");
const i = process.argv.indexOf("--frames"), list = i > 0 ? process.argv[i + 1].split(",").map(Number) : null;
const MIME = { ".png": "image/png", ".html": "text/html", ".js": "text/javascript", ".json": "application/json", ".woff2": "font/woff2", ".wav": "audio/wav" };
const server = http.createServer((q, r) => { const p = path.join(ROOT, decodeURIComponent(new URL(q.url, "http://x").pathname)); if (!p.startsWith(ROOT + path.sep) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { r.writeHead(404); return r.end(); } r.writeHead(200, { "content-type": MIME[path.extname(p)] || "application/octet-stream" }); fs.createReadStream(p).pipe(r); });
await new Promise(r => server.listen(0, "127.0.0.1", r));
const browser = await chromium.launch({ args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
const open = async () => { const p = await browser.newPage({ viewport: { width: 1080, height: 1920 } }); p.on("pageerror", e => { console.error("page error:", e.message); process.exit(1); }); p.on("console", m => { if (m.type() === "error") console.error(m.text().slice(0, 1500)); }); await p.goto(`http://127.0.0.1:${server.address().port}/${path.basename(DIR)}/${process.env.PAGE || "film"}.html?render`); await p.waitForFunction(() => window.filmReady, null, { timeout: 60000 }); return p; };
const grab = async (p, f, file) => { const r = await p.evaluate(f => { const c = document.getElementById("c"), j = () => c.toDataURL("image/jpeg", .96).split(",")[1]; FILM.renderFrame(f); const a = j(); FILM.drawMark(); return [a, j()]; }, f); fs.writeFileSync(file, Buffer.from(r[0], "base64")); fs.writeFileSync(file.replace(/f(\d+)\.jpg$/, "m$1.jpg"), Buffer.from(r[1], "base64")); };
const dir = list ? path.join(OUT, "check") : fs.mkdtempSync(path.join(os.tmpdir(), "bh-")); fs.mkdirSync(dir, { recursive: true });
const p0 = await open(), { FRAMES, FPS, starts } = await p0.evaluate(() => ({ FRAMES: FILM.FRAMES, FPS: FILM.FPS, starts: FILM.starts })); console.log("shots at", starts.map(x => x.toFixed(2)).join(" "), "frames", FRAMES);
const jobs = list || [...Array(FRAMES).keys()], pages = [p0]; while (pages.length < Math.min(4, jobs.length)) pages.push(await open());
let n = 0; await Promise.all(pages.map(async p => { while (n < jobs.length) { const f = jobs[n++]; await grab(p, f, path.join(dir, `f${String(f).padStart(4, "0")}.jpg`)); if (f % 150 === 0) console.log("frame", f); } }));
await browser.close(); server.close();
if (!list) {   // two versions from one pass: clean, and with channel/watermark-video.png
  const enc = (pre, name) => new Promise((ok, no) => execFile("ffmpeg", ["-y", "-loglevel", "error", "-framerate", String(FPS), "-i", path.join(dir, pre + "%04d.jpg"), "-i", path.join(OUT, "mix.wav"), "-c:v", "libx264", "-threads", "2", "-preset", "medium", "-crf", "20", "-maxrate", "9M", "-bufsize", "18M", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-t", String(FRAMES / FPS), "-movflags", "+faststart", path.join(OUT, name)], e => e ? no(e) : ok(console.log("wrote out/" + name))));
  await Promise.all([enc("f", "fall-through-earth.mp4"), enc("m", "fall-through-earth-watermarked.mp4")]); fs.rmSync(dir, { recursive: true, force: true });
}
