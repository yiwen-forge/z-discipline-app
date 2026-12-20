from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
OUT_DIR = ROOT / "icons"
FONT_CANDIDATES = [
    Path("C:/Windows/Fonts/arialbd.ttf"),
    Path("C:/Windows/Fonts/arial.ttf"),
]


def load_font(size):
    for candidate in FONT_CANDIDATES:
        if candidate.exists():
            return ImageFont.truetype(str(candidate), size)
    return ImageFont.load_default()


def make_gradient(size, top, bottom):
    image = Image.new("RGBA", (size, size))
    for y in range(size):
        ratio = y / max(size - 1, 1)
        color = tuple(
            round(top[channel] + (bottom[channel] - top[channel]) * ratio)
            for channel in range(3)
        )
        for x in range(size):
            image.putpixel((x, y), (*color, 255))
    return image


def make_icon(size, maskable=False):
    image = make_gradient(size, (23, 79, 74), (159, 58, 40))
    draw = ImageDraw.Draw(image)
    if not maskable:
        mask = Image.new("L", (size, size), 0)
        ImageDraw.Draw(mask).rounded_rectangle(
            (0, 0, size - 1, size - 1), radius=int(size * 0.2), fill=255
        )
        image.putalpha(mask)

    outer_margin = int(size * 0.2 if maskable else size * 0.14)
    inner_size = size - outer_margin * 2
    draw.rounded_rectangle(
        (
            outer_margin,
            outer_margin,
            outer_margin + inner_size,
            outer_margin + inner_size,
        ),
        radius=int(inner_size * 0.12),
        fill="#fff5e2",
    )
    font = load_font(int(size * (0.34 if maskable else 0.46)))
    draw.text(
        (size / 2, size * (0.55 if maskable else 0.53)),
        "Z",
        font=font,
        fill="#b7442b",
        anchor="mm",
    )
    draw.ellipse(
        (
            size * 0.15,
            size * 0.15,
            size * 0.19,
            size * 0.19,
        ),
        fill="#e2a035",
    )
    draw.ellipse(
        (
            size * 0.81,
            size * 0.78,
            size * 0.85,
            size * 0.82,
        ),
        fill="#64a795",
    )
    return image


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    make_icon(192).save(OUT_DIR / "icon-192.png")
    make_icon(512).save(OUT_DIR / "icon-512.png")
    make_icon(512, maskable=True).save(OUT_DIR / "icon-512-maskable.png")
    make_icon(180).save(OUT_DIR / "apple-touch-icon.png")
    print("icons generated in", OUT_DIR)


if __name__ == "__main__":
    main()
