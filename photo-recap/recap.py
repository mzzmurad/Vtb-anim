#!/usr/bin/env python3
"""
"my 2026" photo recap: an infinite zoom-out photo dump.

Each photo shrinks into a small inset while the next photo opens up around
it. The old photo stays visible as a tiny picture-in-picture, and a fixed
typewriter title sits in the middle.

    python3 recap.py photos/                 # renders out/my-2026.mp4
    python3 recap.py photos/ --size 1080x1920 --title "my 2026" --step 0.6

Photos are used in file-name order (01.jpg, 02.jpg, ...). Any size or
orientation works: each is centre-cropped to fill the frame.
"""
import argparse, math, os, random, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
EXTS = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif", ".bmp", ".tif", ".tiff"}


def fit_whole(im, W, H, k):
    """Whole photo, full width, centred on a blurred, darkened copy of itself."""
    cw, ch = int(W * k), int(H * k)
    bg = ImageOps.fit(im, (cw // 8, ch // 8), Image.BILINEAR).filter(ImageFilter.GaussianBlur(6))
    bg = bg.resize((cw, ch), Image.BILINEAR).point(lambda v: int(v * 0.45))
    fg = im.resize((cw, max(1, round(cw * im.height / im.width))), Image.LANCZOS)
    bg.paste(fg, (0, (ch - fg.height) // 2))
    return bg


def load_photos(folder, W, H, oversample, wide="fill"):
    try:  # iPhone HEIC support if pillow-heif is installed
        import pillow_heif
        pillow_heif.register_heif_opener()
    except ImportError:
        pass
    files = sorted(f for f in os.listdir(folder) if os.path.splitext(f)[1].lower() in EXTS)
    if len(files) < 2:
        sys.exit(f"Need at least 2 photos in {folder}, found {len(files)}")
    out = []
    for f in files:
        im = ImageOps.exif_transpose(Image.open(os.path.join(folder, f))).convert("RGB")
        # Cover-crop to the frame, stored larger than the frame so zooms stay sharp
        # Keep up to `oversample`x the frame, but never upscale past the photo's own resolution
        if wide == "fit" and im.width >= im.height:
            k = max(1.0, min(oversample, im.width / W))
            im = fit_whole(im, W, H, k)
            out.append(im)
            print(f"  {f}  {im.size} (whole photo)", file=sys.stderr)
            continue
        native = min(im.width / W, im.height / H)
        k = max(1.0, min(oversample, native))
        im = ImageOps.fit(im, (int(W * k), int(H * k)), Image.LANCZOS, centering=face_centering(im, W, H))
        out.append(im)
        print(f"  {f}  {im.size}", file=sys.stderr)
    return files, out


def detect_faces(img, thresh=0.3, scores=False):
    """Face boxes in img as normalised (x0, y0, x1, y1), padded generously (hair, chin)."""
    model = os.path.join(HERE, "models", "yunet.onnx")
    try:
        import cv2, numpy as np
    except ImportError:
        print("  (opencv not installed: insets placed at random)", file=sys.stderr)
        return []
    w, h = img.size
    sc = 640 / max(w, h)
    sm = np.array(img.resize((int(w * sc), int(h * sc))))[:, :, ::-1].copy()
    det = cv2.FaceDetectorYN.create(model, "", (sm.shape[1], sm.shape[0]), thresh)
    _, found = det.detect(sm)
    out = []
    for f in ([] if found is None else found):
        x, y, bw, bh = (float(v) for v in f[:4])
        X, Y = sm.shape[1], sm.shape[0]
        box = ((x - 0.35 * bw) / X, (y - 0.45 * bh) / Y, (x + 1.35 * bw) / X, (y + 1.3 * bh) / Y)
        out.append((box, float(f[-1]), bw * bh) if scores else box)
    return out


def face_centering(im, W, H):
    """Where to crop a photo that is wider or taller than the frame, so the faces stay in shot."""
    # Only the confident, prominent faces decide the crop (not blurry background people)
    found = [f for f in detect_faces(im, scores=True) if f[1] >= 0.6]
    if not found:
        return (0.5, 0.5)
    big = max(f[2] for f in found)
    faces = [f[0] for f in found if f[2] >= 0.3 * big]
    fx0 = max(0.0, min(f[0] for f in faces)); fx1 = min(1.0, max(f[2] for f in faces))
    fy0 = max(0.0, min(f[1] for f in faces)); fy1 = min(1.0, max(f[3] for f in faces))
    cw = min(1.0, (im.height * W / H) / im.width)   # kept width, as a fraction of the photo
    ch = min(1.0, (im.width * H / W) / im.height)   # kept height
    def axis(lo, hi, keep):
        if keep >= 0.999:
            return 0.5
        start = min(max((lo + hi) / 2 - keep / 2, 0.0), 1 - keep)
        return start / (1 - keep)
    return (axis(fx0, fx1, cw), axis(fy0, fy1, ch))


def place_inset(faces, s0, rnd, prev):
    """Pick a top-left (x, y) and size for an inset that overlaps no face (or as little as possible)."""
    best = None
    for s in (s0, s0 * 0.85, s0 * 0.7, s0 * 0.55):
        cands = []
        for gx in range(25):
            for gy in range(25):
                x = 0.04 + (0.92 - s) * gx / 24
                y = 0.05 + (0.90 - s) * gy / 24
                hit = sum(max(0, min(x + s, f[2]) - max(x, f[0])) * max(0, min(y + s, f[3]) - max(y, f[1]))
                          for f in faces)
                cands.append((hit, x, y))
        free = [c for c in cands if c[0] == 0]
        if free:
            # Prefer spots away from the previous inset so it wanders around the frame
            if prev:
                free.sort(key=lambda c: -((c[1] - prev[0]) ** 2 + (c[2] - prev[1]) ** 2))
                free = free[:max(1, len(free) // 2)]
            _, x, y = rnd.choice(free)
            return (x, y), s
        m = min(cands)
        if best is None or m[0] < best[0][0]:
            best = (m, s)
    (_, x, y), s = best
    return (x, y), s


SR = 44100


def _load_audio(path):
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def _find_loop(x, min_len=6.0, win_after=2.0, win_before=1.0, hop=512, n=2048):
    """Two moments in the song that sound alike (same spot in the bar), for a seamless repeat.
    Compares log-band spectra of the music around every pair of points at least min_len apart."""
    import numpy as np
    m = x.mean(1)
    fr = (len(m) - n) // hop
    idx = np.arange(n)[None, :] + hop * np.arange(fr)[:, None]
    spec = np.abs(np.fft.rfft(m[idx] * np.hanning(n), axis=1))
    edges = np.unique(np.geomspace(2, spec.shape[1] - 1, 49).astype(int))
    F = np.log1p(np.stack([spec[:, a:b].mean(1) for a, b in zip(edges[:-1], edges[1:])], 1) * 10)
    F /= np.linalg.norm(F, axis=1, keepdims=True) + 1e-9
    fps, N = SR / hop, len(F)
    # Only loop inside the part where the song is actually playing (skip silent head, abrupt tail)
    loud = np.sqrt((x ** 2).mean(1))
    on = np.convolve(loud > 0.02 * loud.max(), np.ones(SR // 10), "same") > 0
    s0 = np.argmax(on) / SR + 0.3
    s1 = (len(on) - np.argmax(on[::-1])) / SR - 0.8
    wa, wb = int(win_after * fps), int(win_before * fps)
    best = (1e9, None, None)
    for L in range(int(min_len * fps), N):
        d = 1 - (F[:N - L] * F[L:]).sum(1)
        c = np.concatenate([[0], np.cumsum(d)])
        i = np.arange(wb, N - L - wa)
        if len(i) == 0:
            break
        score = (c[i + wa] - c[i - wb]) / (wa + wb)
        t = i / fps
        score = np.where((t >= s0) & (t + L / fps <= s1), score, 1e9)
        k = int(np.argmin(score))
        if score[k] < best[0]:
            best = (float(score[k]), t[k], t[k] + L / fps)
    return best


def fit_audio(path, total, out_wav, xfade=0.06, fade_out=1.2):
    """Write the song, made exactly `total` seconds long: if it is too short, it repeats a
    musically matching section (equal-power crossfade at each seam, no clicks); ends with a fade."""
    import numpy as np
    x = _load_audio(path)
    need = int(total * SR)
    if len(x) < need:
        score, a, b = _find_loop(x)
        print(f"  music: repeating {a:.2f}-{b:.2f} s (match {score:.3f})", file=sys.stderr)
        A, B, X = int(a * SR), int(b * SR), int(xfade * SR)
        ramp = np.linspace(0, np.pi / 2, X)[:, None]
        y = x[:B].copy()
        while len(y) < need:
            seg = x[A:B]
            y[-X:] = y[-X:] * np.cos(ramp) + seg[:X] * np.sin(ramp)
            y = np.concatenate([y, seg[X:]])
        x = y
    x = x[:need].copy()
    f = int(fade_out * SR)
    x[-f:] *= np.linspace(1, 0, f)[:, None] ** 2
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", out_wav],
                   input=x.astype(np.float32).tobytes(), check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("photos", nargs="?", default=os.path.join(HERE, "photos"))
    ap.add_argument("-o", "--out", default=os.path.join(HERE, "out", "my-2026.mp4"))
    ap.add_argument("--size", default="1080x1920", help="WxH (default full-screen 9:16 reel; 1080x900 matches the reference frame)")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--step", type=float, default=1.0, help="seconds per photo")
    ap.add_argument("--hold-start", type=float, default=0.6)
    ap.add_argument("--hold-end", type=float, default=0.9)
    ap.add_argument("--inset", type=float, default=0.3, help="inset size as a fraction of the frame")
    ap.add_argument("--title", default="my 2026")
    ap.add_argument("--title-size", type=float, default=0.052, help="font size as a fraction of frame width")
    ap.add_argument("--audio", default=os.path.join(HERE, "soundtrack.m4a"), help="'' for silent")
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--anim-fps", type=float, default=10,
                    help="stop-motion rate: the picture only changes this often (0 = smooth)")
    ap.add_argument("--snap", type=float, default=0.7,
                    help="fraction of each step spent zooming; the rest holds")
    ap.add_argument("--jitter", type=float, default=0.006,
                    help="hand-held shake per stop-motion frame, as a fraction of the frame (0 = off)")
    ap.add_argument("--wide", choices=["fill", "fit"], default="fill",
                    help="landscape/square photos: fill = crop to fill the screen, fit = show the whole photo")
    ap.add_argument("--no-faces", action="store_true", help="place insets at random, ignoring faces")
    ap.add_argument("--preview", action="store_true", help="half-res fast render")
    ap.add_argument("--stills", default="", help="comma list of seconds to save as PNG instead of video")
    a = ap.parse_args()

    W, H = map(int, a.size.lower().split("x"))
    if a.preview:
        W, H = W // 2 // 2 * 2, H // 2 // 2 * 2
    names, imgs = load_photos(a.photos, W, H, 1.0 / a.inset, a.wide)
    N = len(imgs)
    rnd = random.Random(a.seed)

    # Where photo i-1 sits inside photo i: (x, y) top-left and size sz[i], all normalised.
    # The inset is placed where it covers no detected face in photo i.
    faces = [[] for _ in imgs] if a.no_faces else [detect_faces(im) for im in imgs]
    # photos/avoid.txt: extra areas to keep clear (pets, anything the detector misses), one per line:
    #   28.jpg 0.45 0.08 0.92 0.36      <- file, then x0 y0 x1 y1 as fractions of the frame
    avoid_file = os.path.join(a.photos, "avoid.txt")
    if os.path.exists(avoid_file):
        for line in open(avoid_file):
            parts = line.split("#")[0].split()
            if len(parts) == 5 and parts[0] in names:
                faces[names.index(parts[0])].append(tuple(float(v) for v in parts[1:]))
    pos, sz = [None], [a.inset]
    for i in range(1, N):
        p, s_i = place_inset(faces[i], a.inset, rnd, pos[-1])
        pos.append(p)
        sz.append(s_i)
        print(f"  {names[i]}: {len(faces[i])} face(s), inset {s_i:.2f} at ({p[0]:.2f}, {p[1]:.2f})", file=sys.stderr)

    font = ImageFont.truetype(os.path.join(HERE, "fonts", "courier-prime-latin-700-normal.woff"),
                              max(10, int(W * a.title_size)))
    # Pre-render title with a soft shadow
    title = None
    if a.title:
        tw, th = font.getbbox(a.title)[2], font.getbbox(a.title)[3]
        pad = int(font.size * 0.6)
        title = Image.new("RGBA", (tw + 2 * pad, th + 2 * pad), (0, 0, 0, 0))
        sh = Image.new("L", title.size, 0)
        ImageDraw.Draw(sh).text((pad, pad), a.title, font=font, fill=150)
        sh = sh.filter(ImageFilter.GaussianBlur(font.size * 0.12))
        title.paste((0, 0, 0, 255), (0, 0), sh)
        ImageDraw.Draw(title).text((pad, pad), a.title, font=font, fill=(255, 255, 255, 240))

    def draw(frame, i, rect, depth):
        """Draw photo i so that its full extent maps to screen rect (x0,y0,x1,y1)."""
        x0, y0, x1, y1 = rect
        if depth > 4 or x1 - x0 < 3:
            return
        cx0, cy0, cx1, cy1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
        if cx1 - cx0 < 1 or cy1 - cy0 < 1:
            return
        img = imgs[i]
        iw, ih = img.size
        sx, sy = iw / (x1 - x0), ih / (y1 - y0)
        box = ((cx0 - x0) * sx, (cy0 - y0) * sy, (cx1 - x0) * sx, (cy1 - y0) * sy)
        ox, oy = math.floor(cx0), math.floor(cy0)
        tw_, th_ = math.ceil(cx1) - ox, math.ceil(cy1) - oy
        # Expand box to whole-pixel target to avoid seams
        box = (max(0.0, (ox - x0) * sx), max(0.0, (oy - y0) * sy),
               min(iw, (ox + tw_ - x0) * sx), min(ih, (oy + th_ - y0) * sy))
        piece = img.resize((tw_, th_), Image.BILINEAR, box=box,
                           reducing_gap=None if (x1 - x0) > W * 0.5 else 2.0)
        frame.paste(piece, (ox, oy))
        if i > 0:
            px, py = pos[i]
            s = sz[i]
            w, h = x1 - x0, y1 - y0
            draw(frame, i - 1, (x0 + px * w, y0 + py * h, x0 + (px + s) * w, y0 + (py + s) * h), depth + 1)

    total = a.hold_start + (N - 1) * a.step + a.hold_end

    def render(t):
        frame = Image.new("RGB", (W, H))
        q = None
        if a.anim_fps > 0:  # stop motion: hold each drawing for 1/anim_fps s
            q = int(math.floor(t * a.anim_fps + 1e-6))
            t = q / a.anim_fps
        tt = t - a.hold_start
        if tt < 0:
            k, p = 0, 1.0
        else:
            k = min(N - 1, 1 + int(tt // a.step))
            p = 1.0 if k == N - 1 and tt >= (N - 1) * a.step else (tt % a.step) / a.step
            if tt >= (N - 1) * a.step:
                k, p = N - 1, 1.0
        # Photo k is opening up; at p=0 the view is exactly its inset (photo k-1 full screen)
        if k == 0:
            v, ox, oy = 1.0, 0.0, 0.0
        else:
            e = 1 - (1 - min(1.0, p / a.snap)) ** 2   # fast snap out, then hold
            s = sz[k]
            v = s ** (1 - e)                       # view size, in photo-k units, exponential zoom
            u = (v - s) / (1 - s)                  # 0 at inset, 1 at full frame
            ox, oy = pos[k][0] * (1 - u), pos[k][1] * (1 - u)
        # Map photo k's full extent to screen given view (ox, oy, v)
        rect = (-ox / v * W, -oy / v * H, (1 - ox) / v * W, (1 - oy) / v * H)
        if a.jitter > 0 and q is not None:  # small random nudge per frame, slightly overscaled so no edges show
            jr = random.Random(a.seed * 100003 + q)
            J = a.jitter
            z = 1 + 2.5 * J + jr.uniform(0, J)
            dx, dy = jr.uniform(-J, J) * W, jr.uniform(-J, J) * H
            cx, cy = W / 2 + dx, H / 2 + dy
            rect = (cx + (rect[0] - W / 2) * z, cy + (rect[1] - H / 2) * z,
                    cx + (rect[2] - W / 2) * z, cy + (rect[3] - H / 2) * z)
        draw(frame, k, rect, 0)
        if title:
            frame.paste(title, ((W - title.width) // 2, (H - title.height) // 2), title)
        return frame

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    if a.stills:
        base = os.path.splitext(a.out)[0]
        for sec in a.stills.split(","):
            fn = f"{base}-{float(sec):05.2f}s.png"
            render(float(sec)).save(fn)
            print(fn)
        return

    nfr = int(round(total * a.fps))
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(a.fps), "-i", "-"]
    if a.audio and os.path.exists(a.audio):
        wav = os.path.splitext(a.out)[0] + "-audio.wav"
        fit_audio(a.audio, total, wav)
        cmd += ["-i", wav, "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "192k", "-shortest"]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", "-preset", "medium",
            "-movflags", "+faststart", a.out]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(nfr):
        ff.stdin.write(render(f / a.fps).tobytes())
        if f % 30 == 0:
            print(f"\r  frame {f}/{nfr}", end="", file=sys.stderr)
    ff.stdin.close()
    ff.wait()
    print(f"\n{N} photos, {total:.1f} s -> {a.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
