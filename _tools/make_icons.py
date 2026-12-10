"""Generate SVG + PNG PWA icons (teal #0f766e with white 'R') for IELTS Reading."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent

SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <rect width="64" height="64" rx="14" fill="#0f766e"/>
  <text x="32" y="45" text-anchor="middle" font-family="Georgia,serif" font-size="40" font-weight="700" fill="#ffffff">R</text>
</svg>
"""


def make_png(path: Path, size: int, maskable: bool = False):
    img = Image.new("RGBA", (size, size), (15, 118, 110, 255))
    draw = ImageDraw.Draw(img)
    if not maskable:
        # Rounded corners mask
        mask = Image.new("L", (size, size), 0)
        md = ImageDraw.Draw(mask)
        r = int(size * 0.22)
        md.rounded_rectangle([0, 0, size - 1, size - 1], radius=r, fill=255)
        img.putalpha(mask)
    font_size = int(size * (0.50 if maskable else 0.62))
    font = None
    for cand in ["georgiab.ttf", "Georgia Bold.ttf", "timesbd.ttf", "arialbd.ttf", "segoeui.ttf"]:
        try:
            font = ImageFont.truetype(cand, font_size)
            break
        except OSError:
            pass
    if font is None:
        font = ImageFont.load_default()
    bbox = draw.textbbox((0, 0), "R", font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x = (size - tw) / 2 - bbox[0]
    y = (size - th) / 2 - bbox[1] - size * 0.02
    draw.text((x, y), "R", fill=(255, 255, 255, 255), font=font)
    img.save(path)


def main():
    (ROOT / "icon.svg").write_text(SVG, encoding="utf-8")
    make_png(ROOT / "icon-192.png", 192, maskable=False)
    make_png(ROOT / "icon-512.png", 512, maskable=False)
    make_png(ROOT / "icon-maskable-512.png", 512, maskable=True)
    print("Generated icon.svg + PNG icons.")


if __name__ == "__main__":
    main()
