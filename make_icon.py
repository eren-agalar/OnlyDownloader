"""OnlyDownloader simgesini (icon.ico + icon.png) üretir. Derleme sırasında ExeOlustur.bat çalıştırır.

Her boyut 4 kat büyük çizilip LANCZOS ile küçültülür (yumuşak kenarlar); küçük boyutlarda çizgiler kalınlaşır.
"""
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).parent
TOP, BOTTOM, INK = (74, 222, 128), (22, 163, 74), (15, 23, 42)  # #4ADE80 -> #16A34A, ok: #0F172A
SIZES = [16, 20, 24, 32, 40, 48, 64, 128, 256]


def round_line(d, p1, p2, w):
    d.line((p1, p2), fill=INK, width=round(w))
    r = w / 2
    for x, y in (p1, p2):
        d.ellipse((x - r, y - r, x + r, y + r), fill=INK)


def render(size):
    s = size * 4
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    # dikey renk geçişli zemin, yuvarlatılmış kare maskesiyle
    grad = Image.new("RGBA", (s, s))
    gd = ImageDraw.Draw(grad)
    for y in range(s):
        t = y / (s - 1)
        gd.line(((0, y), (s, y)), fill=tuple(round(a + (b - a) * t) for a, b in zip(TOP, BOTTOM)) + (255,))
    pad = s * (0.03 if size <= 32 else 0.06)
    mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask).rounded_rectangle((pad, pad, s - pad, s - pad), radius=s * 0.22, fill=255)
    img.paste(grad, (0, 0), mask)

    # aşağı ok + taban çizgisi
    d = ImageDraw.Draw(img)
    w = s * (0.13 if size <= 24 else 0.11 if size <= 48 else 0.09)
    cx = s / 2
    top, tip = s * 0.22, s * 0.62
    wing = s * 0.19
    round_line(d, (cx, top), (cx, tip), w)
    round_line(d, (cx - wing, tip - wing), (cx, tip), w)
    round_line(d, (cx + wing, tip - wing), (cx, tip), w)
    base_y = s * 0.78
    round_line(d, (s * 0.28, base_y), (s * 0.72, base_y), w)
    return img.resize((size, size), Image.LANCZOS)


images = [render(n) for n in SIZES]
images[-1].save(HERE / "icon.ico", sizes=[(n, n) for n in SIZES], append_images=images[:-1])
render(512).save(HERE / "icon.png")
