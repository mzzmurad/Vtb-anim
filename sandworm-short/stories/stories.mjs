// node stories.mjs <scenes dir> <overview.jpg>   → 01…09 as 1080×1920 JPGs, plus an overview that marks where each Instagram sticker goes
import { createRequire } from "node:module"; const { chromium } = createRequire(import.meta.url)("playwright");
import fs from "node:fs"; import path from "node:path"; import { fileURLToPath } from "node:url";
const HERE = path.dirname(fileURLToPath(import.meta.url)), [dir, over] = process.argv.slice(2), Y = "#ffe14a", W = "#fff", C = "#7ff0ff", P = "#ff9ad0";
// file, scene, shift down (negative: squeeze the scene down instead, so nothing is cut off), lines [text, y, colour, size], sticker [label, y centre, height]
const ST = [
  ["01-ride-or-run-poll", "sandworm-short-1762", 60, [["A GIANT SANDWORM", 310, W], ["IS RIGHT BEHIND YOU", 415, W], ["RIDE OR RUN?", 555, Y, 165]], ["POLL", 1420, 250]],
  ["02-new-episode", "sandworm-short-1090", 160, [["NEW EPISODE", 340, Y, 150], ["we cooked noodles on a sandworm", 460, W, 62]], ["LINK to the Reel", 1480, 130]],
  ["03-whale-quiz", "sandworm-short-500", -250, [["DUNE'S SANDWORMS ARE", 300, W], ["400 METERS LONG", 415, Y, 135], ["how many blue whales is that?", 525, C, 72]], ["QUIZ", 1350, 420]],
  ["04-whale-answer", "sandworm-short-566", -250, [["13 WHALES!", 330, Y, 185], ["and it would weigh as much", 465, W, 70], ["as 5 aircraft carriers", 545, W, 70]], ["LINK to the Reel", 1480, 130]],
  ["05-real-or-fake-poll", "sandworm-short-1580", 130, [["REAL OR FAKE?", 330, Y, 160], ["this worm hides in the sand", 460, W, 70], ["and snatches fish", 540, W, 70]], ["POLL", 1030, 250]],
  ["06-real-answer", "sandworm-short-1602", 210, [["100% REAL", 330, "#b4ff6a", 185], ["the Bobbit worm lives in the sea", 460, W, 66], ["and can reach 3 meters", 540, W, 66]], ["LINK to the Reel", 1500, 130]],
  ["07-tag-the-stomper", "sandworm-short-177", 210, [["TAG THE BRO", 310, W, 130], ["WHO WOULD STOMP", 435, Y, 135], ["and wake up the worm", 545, C, 72]], ["MENTION", 1500, 130]],
  ["08-noodle-slider", "sandworm-short-1150", 230, [["WORM-COOKED NOODLES", 310, W], ["WOULD YOU EAT?", 440, Y, 150]], ["EMOJI SLIDER", 1590, 180]],
  ["09-next-video-vote", "sandworm-short-1650", 60, [["WHAT SHOULD WE", 310, W], ["TEST NEXT?", 445, Y, 165]], ["POLL", 1430, 330]],
];
const b = await chromium.launch(), p = await b.newPage(), data = (f, m) => `data:${m};base64,` + fs.readFileSync(f).toString("base64");
await p.setContent("<canvas id=c width=1080 height=1920></canvas>"); await p.evaluate(async f => { const x = new FontFace("Chakra", `url(${f})`, { weight: "700", style: "italic" }); await x.load(); document.fonts.add(x); }, data(path.join(HERE, "../../blackhole-short/fonts", fs.readdirSync(path.join(HERE, "../../blackhole-short/fonts")).find(f => /ital/i.test(f) && /woff2$|ttf$/.test(f))), "font/woff2"));
const shots = [];
for (const [name, scene, shift, lines, st] of ST) {
  const r = await p.evaluate(async ({ img, shift, lines, st }) => { const c = document.getElementById("c"), g = c.getContext("2d"), i = new Image(); i.src = img; await i.decode(); g.imageSmoothingEnabled = false; const q = Math.abs(shift); if (q) { g.save(); g.translate(0, q); g.scale(1, -1); g.drawImage(i, 0, 0, 1080, q, 0, 0, 1080, q); g.restore(); } g.imageSmoothingEnabled = shift < 0; if (shift < 0) g.drawImage(i, 0, 0, 1080, 1920, 0, q, 1080, 1920 - q); else g.drawImage(i, 0, 0, 1080, 1920 - q, 0, q, 1080, 1920 - q);   // the sky above is a mirror image, so there is no seam
    const sh = g.createLinearGradient(0, 0, 0, 720); sh.addColorStop(0, "rgba(26,7,51,.45)"); sh.addColorStop(1, "rgba(26,7,51,0)"); g.fillStyle = sh; g.fillRect(0, 0, 1080, 720); g.textAlign = "center"; g.textBaseline = "middle"; g.lineJoin = "round";
    const T = (s, y, col, z = 118) => { g.font = `italic 700 ${z}px Chakra`; const w = g.measureText(s).width; if (w > 930) z *= 930 / w; g.font = `italic 700 ${z}px Chakra`; g.lineWidth = z * .24; g.strokeStyle = "#1a0733"; g.strokeText(s, 540, y + z * .05); g.fillStyle = col; g.fillText(s, 540, y); }; for (const l of lines) T(...l);
    const a = c.toDataURL("image/jpeg", .94); g.fillStyle = "rgba(255,255,255,.82)"; g.strokeStyle = "#1a0733"; g.lineWidth = 8; g.setLineDash([26, 18]); g.beginPath(); g.roundRect(140, st[1] - st[2] / 2, 800, st[2], 44); g.fill(); g.stroke(); g.setLineDash([]); g.fillStyle = "#1a0733"; g.font = "italic 700 72px Chakra"; g.fillText(st[0], 540, st[1]); return [a, c.toDataURL("image/jpeg", .85)]; }, { img: data(path.join(dir, scene + ".jpg"), "image/jpeg"), shift, lines, st });
  fs.writeFileSync(path.join(HERE, name + ".jpg"), Buffer.from(r[0].split(",")[1], "base64")); shots.push(r[1]);
}
await p.setViewportSize({ width: 2100, height: 1500 }); await p.setContent(`<body style="margin:0;background:#1a0733;display:grid;grid-template-columns:repeat(5,1fr);gap:14px;padding:14px;box-sizing:border-box">${shots.map(s => `<img src="${s}" style="width:100%;display:block">`).join("")}</body>`); await p.screenshot({ path: over, type: "jpeg", quality: 90, fullPage: true }); await b.close();
