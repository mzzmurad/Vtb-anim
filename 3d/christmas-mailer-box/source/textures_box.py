# Textures for the opened mailer box: kraft inside, red Christmas print outside, corrugated flute edge.
import numpy as np, math, random, sys
from PIL import Image, ImageDraw, ImageFilter
OUT = sys.argv[1]
rng = np.random.default_rng(11); random.seed(11)


def noise(n, scale, octaves=4):
    out = np.zeros((n, n))
    for o in range(octaves):
        s = max(2, int(n / scale * 2 ** o)); g = rng.random((s + 1, s + 1))
        out += np.asarray(Image.fromarray((g * 255).astype(np.uint8)).resize((n, n), Image.BICUBIC), float) / 255 / 2 ** o
    return out / out.max()


# kraft: warm light kraft with fine fibres
N = 1024
base = np.array([206, 162, 118], float)
fib = noise(N, 256, 3)
streak = np.asarray(Image.fromarray((rng.random((N, N)) * 255).astype(np.uint8)).resize((N // 8, N)).resize((N, N)), float) / 255
a = base[None, None] * (0.93 + 0.07 * fib[..., None] + 0.03 * (streak[..., None] - 0.5))
Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(f'{OUT}/kraft.png')

# outside print: crimson ground with a small diamond lattice, harlequin colour patches,
# round baubles (orange / dark green / magenta) carrying cream doodle snowflakes
N = 1024
img = Image.new('RGB', (N, N), (196, 22, 36)); d = ImageDraw.Draw(img)
# harlequin patches (large diamonds of tone)
tones = [(196, 22, 36), (214, 40, 58), (176, 16, 40), (220, 60, 90), (226, 82, 40), (190, 30, 70)]
D = 170
for i in range(-1, N // D + 2):
    for j in range(-1, 2 * N // D + 3):
        cx, cy = i * D + (j % 2) * D / 2, j * D / 2
        d.polygon([(cx, cy - D / 2), (cx + D / 2, cy), (cx, cy + D / 2), (cx - D / 2, cy)], fill=random.choice(tones))
# small diamond lattice in darker red
s = 22
for i in range(0, N + s, s):
    for j in range(0, N + s, s):
        cx, cy = i + (j // s % 2) * s / 2, j
        d.polygon([(cx, cy - 5), (cx + 5, cy), (cx, cy + 5), (cx - 5, cy)], fill=(150, 10, 30))


def doodle(cx, cy, r, col, w=3):
    for k in range(8):
        t = k * math.pi / 4 + random.uniform(-0.1, 0.1)
        ex, ey = cx + r * math.cos(t), cy + r * math.sin(t)
        d.line([(cx, cy), (ex, ey)], fill=col, width=w)
        for f in (0.5, 0.8):
            bx, by = cx + r * f * math.cos(t), cy + r * f * math.sin(t)
            for sg in (-1, 1):
                tt = t + sg * 0.7
                d.line([(bx, by), (bx + r * 0.22 * math.cos(tt), by + r * 0.22 * math.sin(tt))], fill=col, width=max(1, w - 1))
        d.ellipse([ex - w, ey - w, ex + w, ey + w], fill=col)
    d.ellipse([cx - r * 0.15, cy - r * 0.15, cx + r * 0.15, cy + r * 0.15], outline=col, width=w)


baubles = [(240, 120, 40), (24, 70, 40), (210, 40, 110), (245, 150, 60), (30, 80, 50)]
pts = []
tries = 0
while len(pts) < 16 and tries < 4000:
    tries += 1
    x, y, r = random.uniform(0, N), random.uniform(0, N), random.uniform(55, 85)
    if all((x - a) ** 2 + (y - b) ** 2 > (r + c + 30) ** 2 for a, b, c in pts):
        pts.append((x, y, r))
for x, y, r in pts:
    col = random.choice(baubles)
    for ox in (-N, 0, N):          # draw wrapped copies so the tile repeats seamlessly
        for oy in (-N, 0, N):
            d.ellipse([x + ox - r, y + oy - r, x + ox + r, y + oy + r], fill=col)
            doodle(x + ox, y + oy, r * 0.75, (250, 236, 214))
# loose cream doodles between the baubles
for k in range(40):
    x, y = random.uniform(0, N), random.uniform(0, N)
    if all((x - a) ** 2 + (y - b) ** 2 > (c + 40) ** 2 for a, b, c in pts):
        doodle(x, y, random.uniform(14, 26), (250, 230, 205), 2)
img = img.filter(ImageFilter.GaussianBlur(0.8))
img.save(f'{OUT}/print_christmas_red.png')

# corrugated edge: two kraft liners with a dark wavy flute between them (u repeats every flute)
W, H = 256, 64
img = Image.new('RGB', (W, H), (60, 38, 24)); d = ImageDraw.Draw(img)
d.rectangle([0, 0, W, 9], fill=(190, 148, 106)); d.rectangle([0, H - 10, W, H], fill=(150, 20, 34))  # inner kraft / outer print liner
pts = [(x, H / 2 + (H / 2 - 13) * math.sin(x / W * 2 * math.pi * 4)) for x in range(0, W + 1, 2)]
d.line(pts, fill=(176, 136, 96), width=5)
img.filter(ImageFilter.GaussianBlur(0.6)).save(f'{OUT}/corrugated_edge.png')
print('ok')
