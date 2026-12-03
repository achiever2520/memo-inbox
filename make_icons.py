"""메모 인박스 앱 아이콘 생성 스크립트 (PIL). 실행: python3 make_icons.py"""
from PIL import Image, ImageDraw
import os

HERE = os.path.dirname(os.path.abspath(__file__))
S = 1024
SS = 4
BIG = S * SS

C1 = (76, 141, 255)    # #4C8DFF
C2 = (79, 70, 229)     # #4F46E5
LINE = (76, 141, 255)


def gradient(size):
    img = Image.new("RGB", (size, size))
    px = img.load()
    for y in range(size):
        for x in range(size):
            t = (x + y) / (2 * (size - 1))
            px[x, y] = (
                round(C1[0] + (C2[0] - C1[0]) * t),
                round(C1[1] + (C2[1] - C1[1]) * t),
                round(C1[2] + (C2[2] - C1[2]) * t),
            )
    return img


def mark_layer(size, scale=1.0):
    """흰 메모 카드 + 파란 줄 (RGBA)."""
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    k = size / S * scale
    cx, cy = size / 2, size / 2

    def R(x0, y0, x1, y1):
        return [cx + (x0 - S / 2) * k, cy + (y0 - S / 2) * k,
                cx + (x1 - S / 2) * k, cy + (y1 - S / 2) * k]

    # 카드
    d.rounded_rectangle(R(296, 232, 728, 792), radius=round(76 * k), fill=(255, 255, 255, 255))
    # 줄 4개 (아래로 갈수록 짧고 연하게)
    rows = [
        (376, 372, 648, 416, 255),
        (376, 468, 648, 512, 184),
        (376, 564, 560, 608, 115),
        (376, 660, 488, 704, 64),
    ]
    for x0, y0, x1, y1, a in rows:
        d.rounded_rectangle(R(x0, y0, x1, y1), radius=round(22 * k), fill=(LINE[0], LINE[1], LINE[2], a))
    return layer


def build(rounded=True, radius_ratio=0.226, scale=1.0):
    base = gradient(BIG)
    base = Image.alpha_composite(base.convert("RGBA"), mark_layer(BIG, scale))
    if rounded:
        mask = Image.new("L", (BIG, BIG), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, BIG - 1, BIG - 1],
                                               radius=round(BIG * radius_ratio), fill=255)
        base.putalpha(mask)
    return base


def save(img, name, px):
    img.resize((px, px), Image.LANCZOS).save(os.path.join(HERE, name), optimize=True)
    print("wrote", name, px)


save(build(rounded=True), "icon-192.png", 192)
save(build(rounded=True), "icon-512.png", 512)
save(build(rounded=True), "favicon-32.png", 32)
save(build(rounded=False), "apple-touch-icon-180.png", 180)
save(build(rounded=False, scale=0.74), "icon-maskable-512.png", 512)
