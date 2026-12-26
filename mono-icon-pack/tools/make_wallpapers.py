#!/usr/bin/env python3
"""Draw the white-on-black wallpapers. Usage: make_wallpapers.py OUTPUT_DIR"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

W, H, S = 1440, 3200, 2     # final size, and supersampling for smooth edges


def save(img, out, name):
    img.resize((W, H), Image.LANCZOS).save(out / f"wall_{name}.png", optimize=True)
    img.resize((W // 4, H // 4), Image.LANCZOS).save(out / f"thumb_{name}.png", optimize=True)


def canvas():
    img = Image.new("L", (W * S, H * S), 0)
    return img, ImageDraw.Draw(img)


def orbit(out):
    img, d = canvas()
    cx, cy = W * S * 0.5, H * S * 0.36
    for i in range(1, 15):
        r = i * 95 * S
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=max(40, 215 - i * 13), width=3 * S)
    for i, deg in ((2, 210), (4, 35), (7, 118), (10, 250)):
        a, r, dot = np.radians(deg), i * 95 * S, (10 + i * 2) * S
        x, y = cx + r * np.cos(a), cy + r * np.sin(a)
        d.ellipse([x - dot * 2, y - dot * 2, x + dot * 2, y + dot * 2], fill=0)
        d.ellipse([x - dot, y - dot, x + dot, y + dot], fill=255)
    d.ellipse([cx - 46 * S, cy - 46 * S, cx + 46 * S, cy + 46 * S], fill=255)
    save(img, out, "orbit")


def contour(out):
    rng = np.random.default_rng(11)
    y, x = np.mgrid[0:H * S, 0:W * S].astype(np.float32) / (W * S)
    z = np.zeros_like(x)
    for _ in range(16):
        cx, cy, r = rng.uniform(-.1, 1.1), rng.uniform(-.1, 2.3), rng.uniform(.16, .5)
        z += rng.uniform(-1, 1) * np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / (2 * r * r))
    z *= 13
    gy, gx = np.gradient(z)
    px = np.abs(z - np.round(z)) / (np.hypot(gx, gy) + 1e-5)     # distance to line, in pixels
    major = np.round(z) % 4 == 0
    line = np.clip(np.where(major, 2.6, 1.5) * S / 2 + .5 - px, 0, 1)
    save(Image.fromarray((line * np.where(major, 190, 95)).astype(np.uint8)), out, "contour")


def halftone(out):
    img, d = canvas()
    step, R = 34 * S, 560 * S
    cx, cy = W * S / 2, H * S * .4
    light = np.array([-.55, -.6, .58])
    for row, py in enumerate(np.arange(0, H * S, step * .866)):
        for px in np.arange((row % 2) * step / 2, W * S, step):
            nx, ny = (px - cx) / R, (py - cy) / R
            q = nx * nx + ny * ny
            if q >= 1:
                continue
            shade = max(0, float(np.dot((nx, ny, (1 - q) ** .5), light)))
            r = step * .5 * (.07 + .88 * shade)
            d.ellipse([px - r, py - r, px + r, py + r], fill=255)
    save(img, out, "halftone")


def bend(out):
    img, d = canvas()
    ys = np.arange(-20, H * S + 20, 8 * S)
    cx, cy, R = W * S / 2, H * S * .42, 500 * S
    for x0 in np.arange(-10 * S, W * S + 40 * S, 40 * S):
        u, v = (x0 - cx) / R, (ys - cy) / R
        push = np.exp(-(v ** 2) * 1.9) * np.exp(-(u ** 2) * .9) * np.sin(u * 2.2) * 190 * S
        d.line(list(zip((x0 + push).tolist(), ys.tolist())), fill=165, width=3 * S, joint="curve")
    save(img, out, "bend")


def black(out):
    save(canvas()[0], out, "black")


if __name__ == "__main__":
    target = Path(sys.argv[1])
    target.mkdir(parents=True, exist_ok=True)
    for make in (orbit, contour, halftone, bend, black):
        make(target)
