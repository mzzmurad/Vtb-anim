"""Rearrange the holiday frame (2289x3369 source) into a 1080x1350 (4:5) or 1080x1920 (9:16) grid.

Usage: python3 build_frame.py source.svg out.svg [1080x1350|1080x1920]

The source is split into its tiles and each one is placed in a 4x5 grid of square cells,
so the whole frame is filled with no empty side bars:

    T T T S      T = title lettering      S = samovar     O = ornament
    T T T O      Tr = trees               C = castle circle
    Tr Tr C C    P = paisley   St = star  Te = tea glass  Po = pomegranate
    Tr Tr C C
    P St Te Po
"""
import re, sys

src_path, out_path = sys.argv[1], sys.argv[2]
lines = open(src_path).read().split("\n")
assert lines[0].startswith('<svg width="2289" height="3369"')
i_circle = next(i for i, l in enumerate(lines) if l.startswith('<rect x="978" y="855" width="1303"'))
i_defs = next(i for i, l in enumerate(lines) if l.startswith('<defs>'))
i_end = next(i for i, l in enumerate(lines) if l.startswith('</defs>'))
base = "\n".join(lines[1:i_circle])            # every tile, without the castle circle
circle = "\n".join(lines[i_circle:i_defs - 1])  # the castle circle and its art
title = lines[i_defs - 1]                       # the lettering (one white path)
defs = "\n".join(lines[i_defs + 1:i_end])
assert title.startswith('<path') and 'fill="white"' in title

FORMAT = sys.argv[3] if len(sys.argv) > 3 else "1080x1350"
W, H = map(int, FORMAT.split("x"))
M, G = 6, 6                             # outer margin, gutter (white, as in the source)
COLS, ROWS = 4, (5 if H == 1350 else 7)
CW = (W - 2*M - (COLS-1)*G) / COLS
CH = (H - 2*M - (ROWS-1)*G) / ROWS
BLUE = "#0033CC"

def cell(c, r, cs=1, rs=1):
    return (M + c*(CW+G), M + r*(CH+G), cs*CW + (cs-1)*G, rs*CH + (rs-1)*G)

clips, body = [], []
def place(ref, box, vb, mode="slice", bg=None):
    x, y, w, h = box
    vx, vy, vw, vh = vb
    s = (max if mode == "slice" else min)(w / vw, h / vh)
    tx, ty = x + (w - vw*s)/2 - vx*s, y + (h - vh*s)/2 - vy*s
    cid = f"cell{len(clips)}"
    clips.append(f'<clipPath id="{cid}"><rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}"/></clipPath>')
    g = f'<g clip-path="url(#{cid})">'
    if bg: g += f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="{bg}"/>'
    use = f'<use xlink:href="#{ref}" transform="translate({tx:.3f} {ty:.3f}) scale({s:.6f})"'
    if mode == "meet":   # show only the source tile itself, not its neighbours
        sid = f"src{len(clips)}"
        clips.append(f'<clipPath id="{sid}"><rect x="{vx}" y="{vy}" width="{vw}" height="{vh}"/></clipPath>')
        use = f'<g transform="translate({tx:.3f} {ty:.3f}) scale({s:.6f})"><use xlink:href="#{ref}" clip-path="url(#{sid})"'
        g += use + '/></g>'
        # hide the anti-aliased seam the inner clip leaves, using the cell's own background
        g += (f'<rect x="{tx+vx*s:.2f}" y="{ty+vy*s:.2f}" width="{vw*s:.2f}" height="{vh*s:.2f}" '
              f'stroke="{bg}" stroke-width="3" fill="none"/></g>')
    else:
        g += use + '/></g>'
    body.append(g)

# lettering bbox in the source: 116,134 1209x713; leave breathing room around it
LETTERING = (116-110, 134-90, 1209+220, 713+180)
TREES = (675, 2040, 938, 1313)
CIRCLE = (958, 835, 1343, 1343)
if FORMAT == "1080x1350":
    # T T T S / T T T O / Tr Tr C C / Tr Tr C C / P St Te Po
    place("title",   cell(0, 0, 3, 2), LETTERING, "meet", BLUE)
    place("base",    cell(3, 0), (1441, 12, 836, 836))            # samovar
    place("base",    cell(3, 1), (12, 964, 957, 957))             # ornament
    place("base",    cell(0, 2, 2, 2), TREES, "meet", "#FEFEFE")  # trees
    place("circle",  cell(2, 2, 2, 2), CIRCLE, "meet", BLUE)      # castle circle
    bottom = 4
else:
    # 1080x1920 (9:16):
    #   T  T  T  O
    #   T  T  T  S
    #   Tr Tr C  C
    #   Tr Tr C  C
    #   Tr Tr P  St
    #   Te Te Po Po
    #   Te Te Po Po
    place("title",   cell(0, 0, 3, 2), LETTERING, "meet", BLUE)
    place("base",    cell(3, 0), (12, 964, 957, 957))             # ornament, top right
    place("base",    cell(3, 1), (1441, 12, 836, 836))            # samovar
    place("base",    cell(0, 2, 2, 3), TREES, "meet", "#FEFEFE")  # trees
    place("circle",  cell(2, 2, 2, 2), CIRCLE, "meet", BLUE)      # castle circle
    place("base",    cell(2, 4), (12, 1933, 637, 667))            # paisley
    place("base",    cell(3, 4), (12, 2652, 637, 637))            # star ornament
    place("base",    cell(0, 5, 2, 2), (1640, 2062, 637, 648))    # tea glass
    place("base",    cell(2, 5, 2, 2), (1640, 2722, 637, 635))    # pomegranate
    bottom = None
if bottom is not None:
    place("base",    cell(0, bottom), (12, 1933, 637, 667))           # paisley
    place("base",    cell(1, bottom), (12, 2652, 637, 637))           # star ornament
    place("base",    cell(2, bottom), (1640, 2062, 637, 648))         # tea glass
    place("base",    cell(3, bottom), (1640, 2722, 637, 635))         # pomegranate

svg = f'''<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none" xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink">
<defs>
{defs}
<g id="base">
{base}
</g>
<g id="circle">
{circle}
</g>
<g id="title">
{title}
</g>
{chr(10).join(clips)}
</defs>
<rect width="{W}" height="{H}" fill="white"/>
{chr(10).join(body)}
</svg>
'''
open(out_path, "w").write(svg)
