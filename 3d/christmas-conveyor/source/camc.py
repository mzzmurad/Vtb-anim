# fitted camera for the conveyor shot (conveyor runs along X, rollers along Y, roller tops at z = 0)
import json, os, numpy as np
F_ = json.load(open(os.path.join(os.path.dirname(__file__), 'fit.json')))
W = H = 1024
th, phi, DIST, FL, SX, SY = F_['theta'], F_['phi'], F_['dist'], F_['f'], F_['sx'], F_['sy']
TGT = np.array([F_['tx'], F_['ty'], 0.0])
d = np.array([np.cos(th) * np.cos(phi), np.cos(th) * np.sin(phi), -np.sin(th)])
POS = TGT - d * DIST
RIGHT = np.cross(d, [0, 0, 1]); RIGHT /= np.linalg.norm(RIGHT); UP = np.cross(RIGHT, d)
def proj(P):
    v = np.asarray(P, float) - POS; z = v @ d
    return np.array([W / 2 + (FL / 36 * (v @ RIGHT) / z + SX) * H, H / 2 - (FL / 36 * (v @ UP) / z + SY) * H])
def ray(px, py):
    u = (px - W / 2) / H - SX; w = (H / 2 - py) / H - SY
    r = d + RIGHT * u * 36 / FL + UP * w * 36 / FL; return r / np.linalg.norm(r)
def hit(px, py, n, c):
    r = ray(px, py); n = np.asarray(n, float); t = (c - n @ POS) / (n @ r); return POS + r * t
