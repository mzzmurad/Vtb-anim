// scenes first: node ../../channel/stories/scenes.mjs <scenes dir> ant-short:40@200,85@220,216@200,300@330,1060@260,455@170,550@200,1345@200,1412@330
// node stories.mjs <scenes dir> <overview.jpg>   → 01…09 as 1080×1920 JPGs, plus an overview that marks where each Instagram sticker goes
import { createRequire } from "node:module"; const { chromium } = createRequire(import.meta.url)("playwright");
import fs from "node:fs"; import path from "node:path"; import { fileURLToPath } from "node:url";
const HERE = path.dirname(fileURLToPath(import.meta.url)), [dir, over] = process.argv.slice(2), Y = "#ffe14a", W = "#fff", C = "#7ff0ff", P = "#ff9ad0";
// file, scene, shift down (negative: squeeze the scene down instead, so nothing is cut off), lines [text, y, colour, size], sticker [label, y centre, height]
const ST = [
  ["01-would-you-shrink-poll", "ant-short-40", 0, [["WOULD YOU SHRINK", 310, W], ["TO ANT SIZE?", 445, Y, 165]], ["POLL", 1560, 250]],
  ["02-new-episode", "ant-short-85", 0, [["NEW EPISODE", 340, Y, 150], ["we shrank to the size of an ant", 460, W, 70]], ["LINK to the Reel", 1640, 130]],
  ["03-strong-quiz", "ant-short-216", 0, [["AT ANT SIZE, HOW MUCH", 310, W], ["COULD YOU LIFT?", 435, Y, 150]], ["QUIZ", 1520, 420]],
  ["04-strong-answer", "ant-short-300", 0, [["300× YOUR WEIGHT!", 330, "#b4ff6a", 170], ["that's one whole pea", 450, W, 76]], ["LINK to the Reel", 1700, 130]],
  ["05-noodle-slider", "ant-short-1060", 0, [["A NOODLE AS BIG AS YOU", 310, W], ["COULD YOU FINISH IT?", 440, Y, 150]], ["EMOJI SLIDER", 1640, 180]],
  ["06-fall-quiz", "ant-short-455", 0, [["AN ANT FALLS OFF", 310, W], ["A SKYSCRAPER...", 440, Y, 150]], ["QUIZ", 1620, 330]],
  ["07-fall-answer", "ant-short-550", 0, [["IT'S FINE!", 330, Y, 180], ["tiny things fall slowly in air", 460, W, 72]], ["LINK to the Reel", 1700, 130]],
  ["08-tag-the-bro", "ant-short-1345", 0, [["TAG THE BRO WHO", 310, W, 125], ["NEVER LETS GO", 435, Y, 150], ["of the noodles", 545, C, 80]], ["MENTION", 1700, 130]],
  ["09-next-video-vote", "ant-short-1412", 0, [["WHAT SHOULD WE", 310, W], ["TEST NEXT?", 445, Y, 165]], ["POLL", 1640, 330]],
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
