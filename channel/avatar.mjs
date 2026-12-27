// node avatar.mjs → profile-picture.png (1600×1600) banner.png (2560×1440), watermark-*.png
import { createRequire } from "node:module"; const { chromium } = createRequire(import.meta.url)("playwright");
import http from "node:http"; import fs from "node:fs"; import path from "node:path"; import { fileURLToPath } from "node:url";
const D = path.dirname(fileURLToPath(import.meta.url)), R = path.dirname(D);
const s = http.createServer((q, r) => { const p = path.join(R, new URL(q.url, "http://x").pathname); if (!p.startsWith(R + path.sep) || !fs.existsSync(p)) { r.writeHead(404); return r.end(); } r.writeHead(200, { "content-type": p.endsWith(".js") ? "text/javascript" : p.endsWith(".woff2") ? "font/woff2" : "text/html" }); fs.createReadStream(p).pipe(r); }); await new Promise(k => s.listen(0, "127.0.0.1", k));
const b = await chromium.launch({ args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"] }), p = await b.newPage(); p.on("pageerror", e => console.error(e.message)); p.on("console", m => m.type() === "error" && console.error(m.text().slice(0, 600)));
for (const [page, out, id = "c"] of [["avatar.html", "profile-picture.png"], ["banner.html", "banner.png"], ["watermark.html", "watermark-icon.png", "icon"], ["watermark.html", "watermark-video.png", "mark"]]) {
  await p.goto(`http://127.0.0.1:${s.address().port}/${path.basename(D)}/${page}`); await p.waitForFunction(() => window.done, null, { timeout: 40000 });
  fs.writeFileSync(path.join(D, out), Buffer.from(await p.evaluate(id => document.getElementById(id).toDataURL("image/png").split(",")[1], id), "base64"));
}
await b.close(); s.close();
