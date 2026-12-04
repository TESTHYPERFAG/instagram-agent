#!/usr/bin/env python3
"""Transforme chaque carrousel (content/*.json) en images JPEG 1080x1350 dans images/<id>/NN.jpg.

Usage : python3 tools/render.py            (tous les carrousels sans images)
        python3 tools/render.py --force    (re-génère tout)
        python3 tools/render.py content/2026-12-07-exemple.json
"""
import json
import pathlib
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
W, H = 1080, 1350
BG = (244, 239, 232)       # #F4EFE8 beige clair
SAGE = (168, 184, 160)     # #A8B8A0 vert sauge
INK = (43, 58, 74)         # #2B3A4A bleu nuit
SAGE_SOFT = tuple(int(BG[i] * 0.55 + SAGE[i] * 0.45) for i in range(3))
MARGIN = 120
RESSOURCE = "09 69 32 59 00"

FONT_FILE = ROOT / "assets" / "Nunito.ttf"
FALLBACKS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]


def load_font(size: int, weight: int = 700) -> ImageFont.FreeTypeFont:
    if FONT_FILE.exists():
        font = ImageFont.truetype(str(FONT_FILE), size)
        try:
            font.set_variation_by_axes([weight])
        except Exception:
            pass
        return font
    for path in FALLBACKS:
        if pathlib.Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def wrap(draw, text, font, max_width):
    lines, current = [], ""
    for word in text.split(" "):
        trial = f"{current} {word}".strip()
        if draw.textlength(trial, font=font) <= max_width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def fit_text(draw, text, max_width, max_height, start, minimum, weight):
    """Réduit la taille de police jusqu'à ce que le texte tienne dans la zone."""
    size = start
    while size >= minimum:
        font = load_font(size, weight)
        lines = wrap(draw, text, font, max_width)
        line_h = int(size * 1.32)
        if len(lines) * line_h <= max_height:
            return font, lines, line_h
        size -= 4
    font = load_font(minimum, weight)
    return font, wrap(draw, text, font, max_width), int(minimum * 1.32)


def background(index: int, total: int) -> Image.Image:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    # formes douces abstraites, légèrement différentes selon la slide
    shift = (index * 70) % 260
    d.ellipse([W - 420 + shift // 3, -260, W + 260 + shift // 3, 420], fill=SAGE_SOFT)
    d.ellipse([-300, H - 520 - shift // 4, 340, H + 120 - shift // 4], fill=SAGE_SOFT)
    d.ellipse([W - 250, H - 330, W - 90, H - 170], fill=SAGE)
    return img


def draw_dots(d, index: int, total: int):
    r, gap = 9, 34
    width = (total - 1) * gap
    x0 = (W - width) // 2
    y = H - 85
    for i in range(total):
        cx = x0 + i * gap
        fill = INK if i == index else SAGE
        d.ellipse([cx - r, y - r, cx + r, y + r], fill=fill)


def draw_chevron(d):
    x, y = W - MARGIN - 20, H - 85
    d.line([(x - 12, y - 22), (x + 10, y), (x - 12, y + 22)], fill=INK, width=7, joint="curve")


def render_slide(text: str, index: int, total: int, last: bool) -> Image.Image:
    # le numéro d'aide ne doit jamais être coupé sur deux lignes
    text = text.replace(RESSOURCE, RESSOURCE.replace(" ", "\u00a0"))
    img = background(index, total)
    d = ImageDraw.Draw(img)
    max_w = W - 2 * MARGIN
    if index == 0:
        font, lines, lh = fit_text(d, text, max_w, 760, 108, 60, 800)
    elif last:
        font, lines, lh = fit_text(d, text, max_w, 640, 60, 38, 700)
    else:
        font, lines, lh = fit_text(d, text, max_w, 760, 72, 40, 700)

    block_h = len(lines) * lh
    y = (H - block_h) // 2 - (40 if last else 0)
    for line in lines:
        d.text((MARGIN, y), line, font=font, fill=INK)
        y += lh
    if index == 0:
        d.rounded_rectangle([MARGIN, y + 30, MARGIN + 160, y + 40], radius=5, fill=SAGE)
    draw_dots(d, index, total)
    if not last:
        draw_chevron(d)
    return img


def render_post(path: pathlib.Path, force: bool = False) -> int:
    post = json.loads(path.read_text(encoding="utf-8"))
    out_dir = ROOT / "images" / post["id"]
    slides = post["slides"]
    existing = sorted(out_dir.glob("*.jpg")) if out_dir.exists() else []
    if existing and len(existing) == len(slides) and not force:
        print(f"{post['id']} : images déjà présentes, ignoré")
        return 0
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in existing:
        old.unlink()
    total = len(slides)
    for i, text in enumerate(slides):
        img = render_slide(text, i, total, last=(i == total - 1))
        img.save(out_dir / f"{i + 1:02d}.jpg", "JPEG", quality=95, subsampling=0, optimize=True)
    print(f"{post['id']} : {total} images générées")
    return total


def main(argv):
    force = "--force" in argv
    files = [pathlib.Path(a) for a in argv if a.endswith(".json")]
    if not files:
        files = sorted((ROOT / "content").glob("*.json"))
    for f in files:
        render_post(f, force)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
