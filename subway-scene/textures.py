"""Paints the flat artwork (posters, signs, wall wear) used by build.py."""
import random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).parent
OUT = ROOT / "textures"
OUT.mkdir(exist_ok=True)
random.seed(7)
rng = np.random.default_rng(7)

def font(size): return ImageFont.truetype(str(ROOT / "fonts/LiberationSans-Bold.ttf"), size)

def grime(name, rgb, amount=10, blotch=14, streak=False, size=1024):
    def noise(w, h):
        n = Image.fromarray((rng.random((h, w)) * 255).astype(np.uint8))
        return (np.asarray(n.resize((size, size), Image.BICUBIC), float) - 128) / 128
    a = noise(12, 12) * blotch + noise(90, 90) * amount * .5 + noise(512, 512) * amount * .5
    if streak:
        a += noise(400, 3) * amount
    img = np.clip(np.array(rgb, float)[None, None] + a[..., None], 0, 255)
    Image.fromarray(img.astype(np.uint8)).save(OUT / f"{name}.png")

class Art:
    """Canvas addressed in the reference frame's pixel coordinates."""
    def __init__(self, x0, y0, x1, y1, bg, k=8):
        self.x0, self.y0, self.k = x0, y0, k
        self.im = Image.new("RGB", ((x1 - x0) * k, (y1 - y0) * k), bg)
        self.d = ImageDraw.Draw(self.im)
    def p(self, pts): return [((x - self.x0) * self.k, (y - self.y0) * self.k) for x, y in pts]
    def rect(self, a, b, c, d, fill): self.d.rectangle(self.p([(a, b), (c, d)]), fill=fill)
    def poly(self, pts, fill): self.d.polygon(self.p(pts), fill=fill)
    def line(self, pts, fill, w): self.d.line(self.p(pts), fill=fill, width=int(w * self.k), joint="curve")
    def ring(self, cx, cy, r, fill, w):
        self.d.ellipse(self.p([(cx - r, cy - r), (cx + r, cy + r)]), outline=fill, width=int(w * self.k))
    def dot(self, cx, cy, r, fill): self.d.ellipse(self.p([(cx - r, cy - r), (cx + r, cy + r)]), fill=fill)
    def text(self, x, y, s, size, fill): self.d.text(self.p([(x, y)])[0], s, font=font(int(size * self.k)), fill=fill, anchor="mm")
    def save(self, name):
        a = np.asarray(self.im.filter(ImageFilter.GaussianBlur(.8)), float)
        n = Image.fromarray((rng.random((64, 64)) * 255).astype(np.uint8)).resize(self.im.size, Image.BICUBIC)
        a += ((np.asarray(n, float) - 128) / 128 * 7)[..., None] + rng.normal(0, 3, a.shape[:2])[..., None]
        Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(OUT / f"{name}.png")

def make():
    grime("wall_ochre", (196, 138, 66), 9, 14)
    grime("wall_lower", (164, 108, 74), 9, 14)
    grime("band_beige", (140, 122, 90), 8, 12)
    grime("door_steel", (172, 166, 156), 8, 14, streak=True)
    grime("seat_red", (124, 30, 28), 12, 8)

    grime("floor", (84, 70, 60), 34, 10)
    grime("ceiling", (178, 164, 134), 7, 10)

    # left poster: red starburst
    a = Art(117, 116, 204, 250, (200, 190, 162))
    a.poly([(150, 250), (204, 150), (204, 172), (168, 250)], (215, 171, 112))
    a.poly([(168, 116), (182, 116), (204, 142), (204, 160)], (214, 166, 110))
    a.poly([(176, 116), (190, 116), (204, 131), (204, 141)], (168, 165, 152))
    a.rect(117, 116, 204, 125, (124, 130, 134))
    a.rect(117, 241, 204, 250, (124, 130, 134))
    a.rect(126, 133, 146, 140, (100, 108, 116)); a.rect(150, 133, 153, 140, (100, 108, 116))
    for x in (126, 136): a.rect(x, 143, x + 8, 149, (116, 122, 128))
    a.poly([(130, 201), (144, 188), (131, 174), (146, 173), (141, 158), (154, 166), (163, 153), (170, 168),
            (185, 163), (182, 176), (199, 177), (183, 188), (196, 199), (172, 198), (172, 209), (158, 199),
            (146, 205), (145, 197)], (214, 92, 62))
    for x in (150, 159): a.poly([(x, 171), (x + 6, 169), (x + 10, 185), (x + 4, 187)], (230, 185, 130))
    a.rect(125, 223, 144, 227, (108, 116, 130)); a.rect(125, 231, 160, 236, (108, 116, 130))
    a.save("poster_left")

    # right poster: crossed circle
    a = Art(606, 122, 703, 262, (206, 182, 134))
    a.rect(606, 122, 703, 131, (112, 118, 130))
    for x0, x1 in ((633, 643), (654, 684)): a.rect(x0, 125, x1, 128, (196, 144, 90))
    a.ring(655, 181, 27, (150, 52, 40), 2)
    a.line([(678, 156), (635, 218)], (176, 72, 48), 2.4)
    a.line([(660, 144), (627, 196)], (205, 144, 72), 2.2)
    a.line([(637, 141), (682, 214)], (130, 130, 106), 2.6)
    a.line([(610, 182), (699, 182)], (68, 64, 62), 2.8)
    a.rect(606, 236, 703, 239, (128, 136, 154))
    for i, c in enumerate([(150, 80, 96), (170, 70, 48), (150, 44, 36)]):
        y = 244 + i * 6
        a.rect(610, y, 623, y + 3, c); a.rect(628, y, 641, y + 3, (164, 126, 84))
        a.rect(667, y, 678, y + 3, c if i == 2 else (205, 170, 110)); a.rect(684, y, 697, y + 3, (160, 134, 94))
    a.save("poster_right")

    a = Art(273, 36, 392, 69, (112, 160, 160))
    a.rect(330, 36, 392, 69, (88, 92, 166))
    for i in range(26):
        ang = i / 26 * 6.2832
        a.line([(378, 46), (378 + np.cos(ang) * (15 if i % 2 else 10), 46 + np.sin(ang) * (15 if i % 2 else 10))], (168, 214, 178), 1.1)
    a.rect(278, 43, 311, 47, (78, 92, 160))
    for y in (41, 45, 49, 53): a.line([(334, y), (362 + (y % 8), y)], (205, 206, 236), 1.3)
    a.text(335, 59.5, "RADIO·TAMARA", 11.5, (214, 228, 236))
    a.save("sign_blue")

    a = Art(408, 36, 523, 69, (228, 196, 158))
    a.poly([(408, 53), (470, 50), (500, 69), (408, 69)], (222, 126, 112))
    a.poly([(462, 69), (523, 36), (523, 52), (492, 69)], (232, 168, 134))
    a.rect(414, 44, 440, 51, (196, 74, 82)); a.rect(445, 44, 463, 51, (196, 74, 82))
    a.dot(509, 49, 8, (200, 70, 76)); a.line([(505, 53), (513, 45)], (232, 200, 170), 2)
    a.save("sign_pink")

    a = Art(687, 28, 794, 58, (214, 210, 196))
    a.rect(692, 32, 708, 54, (158, 130, 82)); a.dot(700, 40, 4, (222, 218, 204))
    a.poly([(694, 54), (696, 47), (704, 47), (706, 54)], (222, 218, 204))
    a.rect(712, 32, 772, 54, (150, 148, 138)); a.rect(716, 35, 768, 40, (232, 230, 220))
    a.rect(716, 43, 768, 48, (80, 80, 78)); a.rect(716, 50, 768, 53, (232, 230, 220))
    for x in (722, 750, 760): a.rect(x, 44, x + 10 if x == 722 else x + 5, 47, (225, 222, 212))
    a.save("sign_white")

    a = Art(0, 0, 18, 10, (190, 100, 108), k=16)
    a.rect(1, 1, 17, 9, (222, 190, 176)); a.rect(3, 2, 15, 5, (150, 44, 60)); a.rect(3, 6, 15, 8, (176, 80, 92))
    a.save("ticket")

if __name__ == "__main__":
    make()
