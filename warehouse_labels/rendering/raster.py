"""Shared monochrome label renderer."""

from dataclasses import dataclass
from io import BytesIO
from math import cos, sin, radians, isfinite
from pathlib import Path

import barcode
import qrcode

from PIL import Image, ImageDraw, ImageFont


DIRECTIONS = {
    "Up": -90,
    "Up Right": -45,
    "Right": 0,
    "Down Right": 45,
    "Down": 90,
    "Down Left": 135,
    "Left": 180,
    "Up Left": 225,
}

MAX_PIXELS = 20_000_000

FONT_DIRECTORIES = (
    Path("/usr/share/fonts/truetype/dejavu"),
    Path("/usr/share/fonts/truetype/liberation2"),
)


@dataclass(frozen=True)
class RasterOptions:
    width_mm: float = 50
    height_mm: float = 25
    dpi: int = 300

    margin_left_mm: float = 1
    margin_right_mm: float = 1
    margin_top_mm: float = 1
    margin_bottom_mm: float = 1

    symbology: str = "Code128"

    show_title: bool = True
    show_description: bool = True
    show_code: bool = False

    title_font_pt: float = 8
    description_font_pt: float = 6.5
    code_font_pt: float = 6

    arrow_direction: str = "None"
    arrow_position: str = "Right"
    arrow_size_mm: float = 5

    def __post_init__(self):
        if self.dpi not in (180, 203, 300, 600):
            raise ValueError("Invalid resolution")

        dimensions = (
            self.width_mm,
            self.height_mm,
            self.margin_left_mm,
            self.margin_right_mm,
            self.margin_top_mm,
            self.margin_bottom_mm,
            self.title_font_pt,
            self.description_font_pt,
            self.code_font_pt,
            self.arrow_size_mm,
        )

        if not all(
            isfinite(float(value))
            for value in dimensions
        ):
            raise ValueError("Invalid numeric value")

        if not 6 <= self.width_mm <= 300:
            raise ValueError("Invalid label width")

        if not 3 <= self.height_mm <= 300:
            raise ValueError("Invalid label height")

        if self.width_px * self.height_px > MAX_PIXELS:
            raise ValueError("Label resolution is too large")

        margins = (
            self.margin_left_mm,
            self.margin_right_mm,
            self.margin_top_mm,
            self.margin_bottom_mm,
        )

        if any(value < 0 for value in margins):
            raise ValueError("Invalid margins")

        if self.symbology not in (
            "Code128", "QR", "None"
        ):
            raise ValueError("Invalid barcode type")

        if self.arrow_direction not in (
            "None", *DIRECTIONS
        ):
            raise ValueError("Invalid arrow direction")

        if self.arrow_position not in (
            "Left", "Right"
        ):
            raise ValueError("Invalid arrow position")

        if not 1 <= self.arrow_size_mm <= 100:
            raise ValueError("Invalid arrow size")

        for size in (
            self.title_font_pt,
            self.description_font_pt,
            self.code_font_pt,
        ):
            if not 4 <= size <= 72:
                raise ValueError("Invalid font size")

        if (
            not self.show_title
            and not self.show_description
            and not self.show_code
            and self.symbology == "None"
            and self.arrow_direction == "None"
        ):
            raise ValueError("Label has no content")

    def mm(self, value):
        return round(value * self.dpi / 25.4)

    @property
    def width_px(self):
        return self.mm(self.width_mm)

    @property
    def height_px(self):
        return self.mm(self.height_mm)


@dataclass
class RenderedLabel:
    image: Image.Image
    geometry: dict
    options: RasterOptions

    def png(self):
        output = BytesIO()

        self.image.save(
            output,
            format="PNG",
            dpi=(self.options.dpi, self.options.dpi),
        )

        return output.getvalue()


def get_font(size, dpi, bold=False):
    pixels = max(1, round(size * dpi / 72))

    names = (
        (
            "DejaVuSans-Bold.ttf",
            "LiberationSans-Bold.ttf",
        )
        if bold else (
            "DejaVuSans.ttf",
            "LiberationSans-Regular.ttf",
        )
    )

    for directory in FONT_DIRECTORIES:
        for name in names:
            path = directory / name

            if path.is_file():
                return ImageFont.truetype(
                    str(path), pixels
                )

    raise ValueError(
        "No supported label font installed"
    )


def printable_geometry(options):
    width = options.width_px
    height = options.height_px

    # Reserve equal space on both sides.
    # This preserves the physical horizontal centre,
    # even with asymmetric printer margins.

    horizontal = max(
        options.mm(options.margin_left_mm),
        options.mm(options.margin_right_mm),
    )

    top = options.mm(options.margin_top_mm)
    bottom = height - options.mm(
        options.margin_bottom_mm
    )

    left = horizontal
    right = width - horizontal

    arrow_box = None

    if options.arrow_direction != "None":
        size = options.mm(options.arrow_size_mm)
        gap = max(1, options.mm(1))

        if size > bottom - top:
            raise ValueError(
                "Arrow exceeds printable height"
            )

        y = top + (bottom - top - size) // 2

        x = (
            left
            if options.arrow_position == "Left"
            else right - size
        )

        arrow_box = (
            x, y, x + size, y + size
        )

        left += size + gap
        right -= size + gap

    if right <= left or bottom <= top:
        raise ValueError(
            "Printable area is empty"
        )

    return (
        (left, top, right, bottom),
        arrow_box,
    )


def text_block(text, font, max_width):
    text = str(text or "").strip()

    if not text:
        return None

    if len(text) > 1024:
        raise ValueError("Label text is too long")

    if any(ord(char) < 32 for char in text):
        raise ValueError(
            "Control characters in label text"
        )

    left, top, right, bottom = font.getbbox(text)

    width = right - left
    height = bottom - top

    if width > max_width:
        raise ValueError(
            "Text exceeds available label width"
        )

    if width <= 0 or height <= 0:
        return None

    image = Image.new(
        "1", (width, height), 1
    )

    ImageDraw.Draw(image).text(
        (-left, -top),
        text,
        font=font,
        fill=0,
    )

    return image


def code128_block(code, width, height, options):
    try:
        code.encode("ascii")
    except UnicodeEncodeError as exc:
        raise ValueError(
            "Code128 requires ASCII data"
        ) from exc

    pattern = barcode.get(
        "code128", code
    ).build()[0]

    # Ten quiet-zone modules on each side.
    modules = len(pattern) + 20

    preferred = max(
        2, options.mm(0.254)
    )

    module = min(
        preferred,
        width // modules,
    )

    if module < 2:
        required = (
            modules * 2 * 25.4 / options.dpi
        )

        raise ValueError(
            "Code128 requires at least "
            f"{required:.1f} mm of barcode width. "
            "Use a wider label or QR."
        )

    # Compact tape labels may use shorter bars.
    # Physical scanner acceptance is still required.

    minimum_height = options.mm(4)

    if height < minimum_height:
        raise ValueError(
            "Insufficient Code128 bar height"
        )

    bar_height = min(
        height, options.mm(12)
    )

    image = Image.new(
        "1",
        (modules * module, bar_height),
        1,
    )

    draw = ImageDraw.Draw(image)

    for index, bit in enumerate(pattern):
        if bit == "1":
            x = (index + 10) * module

            draw.rectangle(
                (
                    x, 0,
                    x + module - 1,
                    bar_height - 1,
                ),
                fill=0,
            )

    return image, module


def qr_block(code, width, height, options):
    qr = qrcode.QRCode(
        error_correction=(
            qrcode.constants.ERROR_CORRECT_M
        ),
        box_size=1,
        border=4,
    )

    qr.add_data(code)
    qr.make(fit=True)

    matrix = qr.get_matrix()
    modules = len(matrix)

    module = min(
        width // modules,
        height // modules,
        max(3, options.mm(0.65)),
    )

    if module < 3:
        raise ValueError(
            "Insufficient space for QR code"
        )

    size = modules * module

    image = Image.new(
        "1", (size, size), 1
    )

    draw = ImageDraw.Draw(image)

    for y, row in enumerate(matrix):
        for x, black in enumerate(row):
            if black:
                draw.rectangle(
                    (
                        x * module,
                        y * module,
                        (x + 1) * module - 1,
                        (y + 1) * module - 1,
                    ),
                    fill=0,
                )

    return image, module


def draw_arrow(image, box, direction):
    left, top, right, bottom = box

    size = min(
        right - left,
        bottom - top,
    )

    cx = (left + right - 1) / 2
    cy = (top + bottom - 1) / 2

    angle = radians(
        DIRECTIONS[direction]
    )

    points = [
        (-0.42, -0.10),
        (0.05, -0.10),
        (0.05, -0.30),
        (0.42, 0),
        (0.05, 0.30),
        (0.05, 0.10),
        (-0.42, 0.10),
    ]

    rotated = []

    for x, y in points:
        rotated.append((
            round(
                cx + size * (
                    x * cos(angle)
                    - y * sin(angle)
                )
            ),
            round(
                cy + size * (
                    x * sin(angle)
                    + y * cos(angle)
                )
            ),
        ))

    ImageDraw.Draw(image).polygon(
        rotated, fill=0
    )


def render_label(label, options):
    if not isinstance(options, RasterOptions):
        raise TypeError("RasterOptions required")

    code = str(label.code or "")

    if (
        len(code.encode("utf-8")) > 256
        or any(ord(char) < 32 for char in code)
        or "\x7f" in code
    ):
        raise ValueError("Invalid barcode data")

    if options.symbology != "None" and not code:
        raise ValueError("Barcode is empty")

    content, arrow_box = printable_geometry(
        options
    )

    left, top, right, bottom = content

    available_width = right - left
    available_height = bottom - top

    gap = max(1, options.mm(0.5))

    blocks = []

    text_fields = (
        (
            "title",
            options.show_title,
            label.title,
            options.title_font_pt,
            True,
        ),
        (
            "description",
            options.show_description,
            label.description,
            options.description_font_pt,
            False,
        ),
        (
            "code",
            options.show_code,
            code,
            options.code_font_pt,
            False,
        ),
    )

    for name, enabled, text, size, bold in text_fields:
        if not enabled:
            continue

        font = get_font(
            size, options.dpi, bold
        )

        block = text_block(
            text, font, available_width
        )

        if block is not None:
            blocks.append((name, block))

    module = None

    if options.symbology != "None":
        remaining_height = (
            available_height
            - sum(
                block.height
                for _, block in blocks
            )
            - gap * len(blocks)
        )

        if remaining_height <= 0:
            raise ValueError(
                "Insufficient barcode height"
            )

        builder = (
            code128_block
            if options.symbology == "Code128"
            else qr_block
        )

        symbol, module = builder(
            code,
            available_width,
            remaining_height,
            options,
        )

        # Human-readable code remains below the symbol.
        position = next(
            (
                index
                for index, (name, _) in enumerate(blocks)
                if name == "code"
            ),
            len(blocks),
        )

        blocks.insert(
            position, ("barcode", symbol)
        )

    if not blocks and not arrow_box:
        raise ValueError("Label has no content")

    total_height = (
        sum(
            block.height
            for _, block in blocks
        )
        + max(0, len(blocks) - 1) * gap
    )

    if total_height > available_height:
        raise ValueError(
            "Label content exceeds printable height"
        )

    image = Image.new(
        "1",
        (
            options.width_px,
            options.height_px,
        ),
        1,
    )

    geometry = {
        "width_px": image.width,
        "height_px": image.height,
        "content_box": content,
        "arrow_box": arrow_box,
        "module_px": module,
        "blocks": {},
    }

    y = top + (
        available_height - total_height
    ) // 2

    for name, block in blocks:
        x = (
            image.width - block.width
        ) // 2

        image.paste(block, (x, y))

        geometry["blocks"][name] = (
            x,
            y,
            x + block.width,
            y + block.height,
        )

        y += block.height + gap

    if arrow_box:
        draw_arrow(
            image,
            arrow_box,
            options.arrow_direction,
        )

    return RenderedLabel(
        image=image,
        geometry=geometry,
        options=options,
    )
