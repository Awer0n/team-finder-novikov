from io import BytesIO
from uuid import uuid4

from django.core.files.base import ContentFile
from PIL import Image, ImageDraw, ImageFont, ImageOps

COLORS = ("#E4DFFF", "#FFDACA", "#C9EEE6", "#FFEBB8", "#D5E6FF", "#F8D8E9")


def avatar_path(instance, filename):
    return f"avatars/{uuid4().hex}.png"


def avatar_file(user):
    if user.avatar:
        with Image.open(user.avatar) as source:
            image = ImageOps.fit(
                ImageOps.exif_transpose(source).convert("RGB"), (384, 384)
            )
    else:
        letter = user.name[:1].upper() or "?"
        image = Image.new(
            "RGB", (192, 192), COLORS[sum(map(ord, user.email)) % len(COLORS)]
        )
        for filename in (
            "DejaVuSans-Bold.ttf",
            "arialbd.ttf",
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        ):
            try:
                font = ImageFont.truetype(filename, 94)
                break
            except OSError:
                continue
        else:
            raise RuntimeError("Установите шрифт DejaVu Sans Bold или Arial Bold.")
        draw = ImageDraw.Draw(image)
        left, top, right, bottom = draw.textbbox((0, 0), letter, font=font)
        draw.text(
            (96 - (left + right) / 2, 96 - (top + bottom) / 2),
            letter,
            fill="#302E50",
            font=font,
        )
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return ContentFile(buffer.getvalue(), name="avatar.png")
