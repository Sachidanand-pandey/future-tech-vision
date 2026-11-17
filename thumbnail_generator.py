from PIL import Image, ImageDraw, ImageFont
from config import OUT

def create_thumbnail(image_path, title):
    image = Image.open(image_path).convert("RGB").resize((1080, 1920))
    overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    draw.rectangle((0, 1350, 1080, 1920), fill=(0, 0, 0, 165))
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 72)
    except Exception:
        font = ImageFont.load_default()
    draw.text((50, 1450), title.upper()[:55], font=font, fill="white",
              stroke_width=3, stroke_fill="black")
    result = Image.alpha_composite(image.convert("RGBA"), overlay).convert("RGB")
    path = OUT / "thumbnail.jpg"
    result.save(path, quality=92)
    return path
