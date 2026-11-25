
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

from config import OUT


WIDTH = 1080
HEIGHT = 1920

FONT_SIZE = 76
MAX_TITLE_LINES = 3

FONT_PATHS = [
    # Windows
    "C:/Windows/Fonts/arialbd.ttf",
    "C:/Windows/Fonts/Arial.ttf",

    # Ubuntu / GitHub Actions
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
]


def load_font(size):

    for font_path in FONT_PATHS:

        if Path(font_path).exists():

            try:
                return ImageFont.truetype(
                    font_path,
                    size
                )

            except Exception:
                pass

    return ImageFont.load_default()


def wrap_title(title, draw, font, max_width):

    words = str(title).strip().split()

    if not words:
        return ["FUTURE TECH VISION"]

    lines = []
    current_line = ""

    for word in words:

        test_line = (
            current_line + " " + word
        ).strip()

        width = draw.textbbox(
            (0, 0),
            test_line,
            font=font,
            stroke_width=2
        )[2]

        if width <= max_width:

            current_line = test_line

        else:

            if current_line:
                lines.append(current_line)

            current_line = word

    if current_line:
        lines.append(current_line)

    # Limit the title to three lines.
    # Keep the most important opening words.

    if len(lines) > MAX_TITLE_LINES:

        lines = lines[:MAX_TITLE_LINES]

        last_line = lines[-1]

        while last_line:

            test_line = last_line + "..."

            width = draw.textbbox(
                (0, 0),
                test_line,
                font=font,
                stroke_width=2
            )[2]

            if width <= max_width:
                lines[-1] = test_line
                break

            last_line = last_line[:-1].strip()

    return lines


def create_thumbnail(image_path, title):

    OUT.mkdir(
        parents=True,
        exist_ok=True
    )

    image_path = Path(image_path)

    if not image_path.exists():

        raise FileNotFoundError(
            f"Thumbnail background image not found: {image_path}"
        )

    # Load Blender scene image

    image = Image.open(
        image_path
    ).convert("RGB")

    # Center crop to vertical 9:16

    image_ratio = image.width / image.height
    target_ratio = WIDTH / HEIGHT

    if image_ratio > target_ratio:

        new_width = int(
            image.height * target_ratio
        )

        left = (
            image.width - new_width
        ) // 2

        image = image.crop((
            left,
            0,
            left + new_width,
            image.height
        ))

    else:

        new_height = int(
            image.width / target_ratio
        )

        top = (
            image.height - new_height
        ) // 2

        image = image.crop((
            0,
            top,
            image.width,
            top + new_height
        ))

    image = image.resize(
        (WIDTH, HEIGHT),
        Image.Resampling.LANCZOS
    )

    # Create dark cinematic gradient overlay

    overlay = Image.new(
        "RGBA",
        (WIDTH, HEIGHT),
        (0, 0, 0, 0)
    )

    overlay_pixels = overlay.load()

    for y in range(HEIGHT):

        if y < 1120:
            alpha = 0

        else:

            progress = (
                y - 1120
            ) / (HEIGHT - 1120)

            alpha = int(
                185 * progress
            )

        for x in range(WIDTH):

            overlay_pixels[x, y] = (
                0,
                0,
                0,
                alpha
            )

    image = Image.alpha_composite(
        image.convert("RGBA"),
        overlay
    )

    draw = ImageDraw.Draw(image)

    # Load title font

    font = load_font(FONT_SIZE)

    # Wrap title

    lines = wrap_title(
        title,
        draw,
        font,
        960
    )

    # Draw title

    line_height = FONT_SIZE + 28

    total_height = (
        len(lines) * line_height
    )

    start_y = 1450

    if start_y + total_height > HEIGHT - 70:

        start_y = (
            HEIGHT - 70 - total_height
        )

    for index, line in enumerate(lines):

        y = (
            start_y + index * line_height
        )

        draw.text(
            (60, y),
            line,
            font=font,
            fill=(255, 255, 255),
            stroke_width=4,
            stroke_fill=(0, 0, 0)
        )

    # Small channel branding

    brand_font = load_font(34)

    draw.text(
        (60, 1350),
        "FUTURE TECH VISION",
        font=brand_font,
        fill=(0, 220, 255),
        stroke_width=2,
        stroke_fill=(0, 0, 0)
    )

    # Save thumbnail

    path = OUT / "thumbnail.jpg"

    image.convert("RGB").save(
        path,
        format="JPEG",
        quality=94,
        optimize=True
    )

    print(
        "\nThumbnail created successfully!",
        flush=True
    )

    print(
        "Thumbnail:",
        path,
        flush=True
    )

    return path
