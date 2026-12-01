from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from app.config import settings


def ensure_logo() -> Path:
    path = Path(settings.logo_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.stat().st_size > 100:
        return path

    img = Image.new("RGBA", (400, 88), (31, 107, 74, 220))
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("DejaVuSans-Bold.ttf", 36)
    except OSError:
        font = ImageFont.load_default()
    draw.text((28, 26), "SPORTCLIP", fill=(255, 255, 255, 255), font=font)
    img.save(path)
    return path
