// node scenes.mjs <outdir> film:frame,frame ...   → caption-free stills from the films (e.g. touch-short:20,865; ant-short:40@200 = 200 px more room above)
import { createRequire } from "node:module"; const { chromium } = createRequire(import.meta.url)("playwright");
import http from "node:http"; import fs from "node:fs"; import path from "node:path"; import { fileURLToPath } from "node:url";
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../.."), [out, ...jobs] = process.argv.slice(2); fs.mkdirSync(out, { recursive: true });
const MIME = { ".html": "text/html", ".js": "text/javascript", ".json": "application/json", ".png": "image/png", ".woff2": "font/woff2" };
const srv = http.createServer((q, r) => { const p = path.join(ROOT, decodeURIComponent(new URL(q.url, "http://x").pathname)); if (!p.startsWith(ROOT + path.sep) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { r.writeHead(404); return r.end(); } r.writeHead(200, { "content-type": MIME[path.extname(p)] || "application/octet-stream" }); fs.createReadStream(p).pipe(r); }); await new Promise(r => srv.listen(0, "127.0.0.1", r));
const b = await chromium.launch({ args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
await Promise.all(jobs.map(async j => { const [film, fr] = j.split(":"), p = await b.newPage(); p.on("pageerror", e => { console.error(film, e.message); process.exit(1); }); await p.goto(`http://127.0.0.1:${srv.address().port}/${film}/film.html?render`); await p.waitForFunction(() => window.filmReady, null, { timeout: 60000 });
  await p.evaluate(() => { const P = CanvasRenderingContext2D.prototype; for (const k of ["fillText", "strokeText"]) { const o = P[k]; P[k] = function (s, ...a) { if (s === "TAKEN!") o.call(this, s, ...a); }; } });
  for (const f of fr.split(",")) fs.writeFileSync(path.join(out, `${film}-${f.split("@")[0]}.jpg`), Buffer.from(await p.evaluate(f => { const [n, up] = f.split("@").map(Number); globalThis.SHIFT = up || 0; FILM.renderFrame(n); return document.getElementById("c").toDataURL("image/jpeg", .96).split(",")[1]; }, f), "base64")); }));
await b.close(); srv.close();
