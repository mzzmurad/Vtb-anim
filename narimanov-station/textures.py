"""Paints the stone textures and the (fictional) advertising posters."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).parent
OUT = ROOT / "textures"
rng = np.random.default_rng(11)

def noise(cells, size):
    n = Image.fromarray((rng.random((cells, cells)) * 255).astype(np.uint8))
    return (np.asarray(n.resize((size, size), Image.BICUBIC), float) - 128) / 128

def stone(name, rgb, mottle=8, speck=10, joints=0, joint_shade=-22, size=1024):
    a = noise(10, size) * mottle + noise(70, size) * mottle + rng.normal(0, speck / 2, (size, size))
    if joints:
        for k in range(joints):
            p = k * size // joints
            a[p:p + 3, :] += joint_shade
            a[:, p:p + 3] += joint_shade
    img = np.clip(np.array(rgb, float)[None, None] + a[..., None], 0, 255)
    Image.fromarray(img.astype(np.uint8)).save(OUT / f"{name}.png")

def font(s): return ImageFont.truetype(str(ROOT / "fonts/LiberationSans-Bold.ttf"), s)

W, H = 1024, 512

def poster(name, bg):
    im = Image.new("RGB", (W, H), bg)
    return im, ImageDraw.Draw(im), lambda: im.save(OUT / f"{name}.png")

def posters():
    # 1: groceries
    im, d, save = poster("ad_market", (238, 196, 30))
    d.rectangle((0, 0, W, 120), fill=(186, 28, 34))
    d.text((40, 60), "SƏRFƏLİ QİYMƏTLƏR", font=font(70), fill="white", anchor="lm")
    for i, c in enumerate([(232, 180, 40), (196, 60, 40), (70, 140, 60), (240, 240, 230), (90, 120, 170)]):
        x = 70 + i * 125
        d.rounded_rectangle((x, 230 - (i % 2) * 40, x + 100, 450), 28, fill=c)
        d.rectangle((x + 30, 190 - (i % 2) * 40, x + 70, 235 - (i % 2) * 40), fill=c)
        d.rectangle((x + 10, 300, x + 90, 370), fill=(250, 246, 232))
    d.ellipse((730, 160, 990, 420), fill=(208, 30, 36))
    d.text((860, 290), "8.32", font=font(96), fill="white", anchor="mm")
    save()
    # 2: bakery
    im, d, save = poster("ad_bakery", (240, 226, 204))
    d.rectangle((0, 400, W, H), fill=(40, 150, 72))
    d.text((40, 455), "HƏR GÜN TƏZƏ ÇÖRƏK", font=font(56), fill="white", anchor="lm")
    d.ellipse((60, 270, 660, 400), fill=(188, 168, 140))
    for x, y, r in [(220, 250, 120), (420, 270, 110), (330, 150, 100)]:
        d.ellipse((x - r, y - r * .75, x + r, y + r * .75), fill=(196, 112, 40))
        d.ellipse((x - r * .7, y - r * .55, x + r * .5, y + r * .2), fill=(224, 146, 58))
        for k in range(-1, 2):
            d.line((x + k * 45 - 25, y - 30, x + k * 45 + 25, y + 20), fill=(246, 204, 130), width=14)
    d.ellipse((760, 70, 940, 250), fill=(206, 40, 40))
    d.text((850, 160), "0.90", font=font(66), fill="white", anchor="mm")
    save()
    # 3: city festival
    im, d, save = poster("ad_city", (232, 232, 236))
    for i in range(16):
        x = 40 + i * 62
        h = int(rng.integers(90, 290))
        c = [(196, 60, 120), (70, 70, 110), (60, 140, 180), (230, 130, 50)][i % 4]
        d.rectangle((x, 380 - h, x + 48, 380), fill=c)
        for y in range(380 - h + 16, 370, 34):
            d.rectangle((x + 10, y, x + 38, y + 12), fill=(250, 240, 210))
    d.text((40, 450), "Şəhər festivalı", font=font(60), fill=(40, 40, 48), anchor="lm")
    save()
    # 4: shoes
    im, d, save = poster("ad_shoes", (244, 242, 240))
    for dx, lift in ((300, 0), (600, 50)):
        d.rectangle((dx + 20, 0, dx + 110, 240 - lift), fill=(224, 180, 150))
        d.polygon([(dx, 220 - lift), (dx + 120, 215 - lift), (dx + 150, 300 - lift), (dx + 260, 340 - lift),
                   (dx + 265, 395 - lift), (dx - 10, 395 - lift)], fill=(204, 36, 44))
        d.rounded_rectangle((dx - 20, 385 - lift, dx + 280, 420 - lift), 14, fill=(250, 250, 250), outline=(150, 150, 150), width=3)
    d.text((40, 465), "Rahat addım — yeni kolleksiya", font=font(40), fill=(70, 70, 76), anchor="lm")
    save()
    # 5: metro advertising space
    im, d, save = poster("ad_space", (250, 250, 248))
    d.rectangle((0, 0, 620, H), fill=(120, 124, 132))
    for x, y, r in [(170, 170, 70), (400, 140, 80)]:
        d.ellipse((x - r, y - r, x + r, y + r), fill=(56, 56, 62))
        d.rounded_rectangle((x - r * 1.5, y + r + 10, x + r * 1.5, H + 60), 80, fill=(70, 72, 80))
    d.text((820, 200), "BURADA", font=font(74), fill=(30, 110, 70), anchor="mm")
    d.text((820, 300), "REKLAMINIZ", font=font(54), fill=(30, 30, 34), anchor="mm")
    save()

def make():
    OUT.mkdir(exist_ok=True)
    stone("floor_granite", (122, 120, 132), 7, 26, joints=4, joint_shade=-14)
    stone("floor_edge", (176, 176, 180), 7, 18, joints=4)
    stone("wall_marble", (200, 198, 194), 16, 6, joints=3, joint_shade=-30)
    stone("black_granite", (30, 28, 30), 5, 16, joints=3, joint_shade=14)
    stone("track_bed", (52, 48, 44), 10, 34, size=512)
    posters()

if __name__ == "__main__":
    make()
