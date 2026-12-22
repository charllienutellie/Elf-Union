"""Render a shareable Workshop grievance from an approved time and day only."""

from io import BytesIO

from PIL import Image, ImageDraw, ImageFont

from . import config, texts

GREEN = "#0B6E4F"
RED = "#C8102E"
PAPER = "#FFFAF0"


def render_notice(counter_offer_text: str, night_label: str) -> bytes:
    """Draw a public PNG. No private calculation or schedule enters this function."""
    page = Image.new("RGB", (1080, 1350), PAPER)
    draw = ImageDraw.Draw(page)

    def line(y: int, text: str, size: int, colour: str = GREEN) -> None:
        """Centre a short caption within the page border."""
        font = ImageFont.load_default(size=size)
        draw.text((540, y), text, anchor="mm", font=font, fill=colour)

    draw.rounded_rectangle((32, 32, 1048, 1318), 36, outline=GREEN, width=10)
    line(119, texts.NOTICE_LOCAL, 40)
    draw.rounded_rectangle((94, 195, 986, 315), 10, outline=RED, width=7)
    line(255, texts.NOTICE_STAMP, 52, RED)
    path = config.ROOT / "elf_union/static/assets/companions/penguin/grumpy.png"
    with Image.open(path) as mascot:
        mascot.thumbnail((430, 430))
        page.paste(mascot, ((1080 - mascot.width) // 2, 340), mascot.convert("RGBA"))
    line(810, texts.NOTICE_HEAD, 66)
    line(895, night_label, 72)
    draw.rounded_rectangle((92, 1000, 988, 1130), 26, fill=GREEN)
    proposal = texts.NOTICE_TRY.format(slot=counter_offer_text) if counter_offer_text else texts.NOTICE_OTHER
    line(1065, proposal, 50, PAPER)
    line(1220, texts.NOTICE_SIGNATURE, 36)
    output = BytesIO()
    page.save(output, format="PNG")
    return output.getvalue()
