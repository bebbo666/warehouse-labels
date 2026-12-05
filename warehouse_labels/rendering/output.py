"""Output adapters for the shared raster renderer."""

from base64 import b64encode
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED

from PIL import ImageOps

from warehouse_labels.rendering.raster import (
    render_label,
)


MAX_LABELS = 500
MAX_BATCH_PIXELS = 100_000_000


def validate_copies(copies):
    if type(copies) is not int:
        raise ValueError("Invalid copy count")

    if not 1 <= copies <= MAX_LABELS:
        raise ValueError("Invalid copy count")

    return copies


def render_batch(entries, copies=1):
    validate_copies(copies)

    if not entries:
        raise ValueError("No labels selected")

    if len(entries) * copies > MAX_LABELS:
        raise ValueError("Too many labels")

    pixels = sum(
        options.width_px * options.height_px
        for _, options in entries
    )

    if pixels > MAX_BATCH_PIXELS:
        raise ValueError(
            "Batch is too large for raster rendering"
        )

    return [
        render_label(label, options)
        for label, options in entries
    ]


def export_png(rendered, copies=1):
    validate_copies(copies)

    if not rendered:
        raise ValueError("No labels selected")

    if len(rendered) * copies > MAX_LABELS:
        raise ValueError("Too many labels")

    if len(rendered) == 1 and copies == 1:
        return (
            rendered[0].png(),
            "png",
            "image/png",
        )

    output = BytesIO()

    with ZipFile(
        output,
        "w",
        compression=ZIP_DEFLATED,
    ) as archive:

        for index, label in enumerate(
            rendered, start=1
        ):
            content = label.png()

            for copy in range(1, copies + 1):
                archive.writestr(
                    f"label-{index:04d}-{copy:03d}.png",
                    content,
                )

    return (
        output.getvalue(),
        "zip",
        "application/zip",
    )


def export_zpl(rendered, copies=1):
    validate_copies(copies)

    if not rendered:
        raise ValueError("No labels selected")

    if len(rendered) * copies > MAX_LABELS:
        raise ValueError("Too many labels")

    commands = []

    for label in rendered:
        if label.options.dpi not in (
            203, 300, 600
        ):
            raise ValueError(
                "Unsupported ZPL resolution"
            )

        image = label.image

        # Pillow mode 1 uses white=1, black=0.
        # ZPL graphics use black=1, white=0.
        # Invert only the actual image area and
        # explicitly clear trailing padding bits.

        inverted = ImageOps.invert(
            image.convert("L")
        ).convert(
            "1", dither=0
        )

        bytes_per_row = (
            image.width + 7
        ) // 8

        padded = inverted

        if image.width % 8:
            from PIL import Image

            padded = Image.new(
                "1",
                (
                    bytes_per_row * 8,
                    image.height,
                ),
                0,
            )

            padded.paste(
                inverted, (0, 0)
            )

        data = padded.tobytes()
        length = len(data)

        commands.extend([
            "^XA",
            f"^PW{image.width}",
            f"^LL{image.height}",
            "^LH0,0",
            "^FO0,0",
            (
                f"^GFA,{length},{length},"
                f"{bytes_per_row},"
                f"{data.hex().upper()}"
            ),
            "^FS",
            f"^PQ{copies}",
            "^XZ",
        ])

    return (
        "\n".join(commands) + "\n"
    ).encode("ascii")


def export_pdf(rendered, copies=1, paper="roll"):
    from weasyprint import HTML
    from weasyprint.urls import URLFetcher

    validate_copies(copies)

    if not rendered:
        raise ValueError("No labels selected")

    if len(rendered) * copies > MAX_LABELS:
        raise ValueError("Too many labels")

    if paper not in ("roll", "A4"):
        raise ValueError("Invalid paper format")

    dimensions = {
        (
            label.options.width_mm,
            label.options.height_mm,
        )
        for label in rendered
    }

    if len(dimensions) != 1:
        raise ValueError(
            "Use identical dimensions within a PDF batch"
        )

    width, height = dimensions.pop()

    class LocalOnlyFetcher(URLFetcher):
        def __call__(self, url, *args, **kwargs):
            if not url.startswith(
                "data:image/png;base64,"
            ):
                raise ValueError(
                    "External resources are forbidden"
                )

            return super().__call__(
                url, *args, **kwargs
            )

    fetcher = LocalOnlyFetcher(
        allowed_protocols=("data",),
        fail_on_errors=True,
    )

    elements = []

    for label in rendered:
        encoded = b64encode(
            label.png()
        ).decode("ascii")

        element = (
            '<div class="label">'
            '<img src="data:image/png;base64,'
            + encoded
            + '"></div>'
        )

        elements.extend(
            [element] * copies
        )

    if paper == "roll":
        page = (
            f"@page {{ size: {width}mm "
            f"{height}mm; margin: 0; }}"
        )

        layout = """
        .label {
            display: block;
            break-after: page;
        }
        .label:last-child {
            break-after: auto;
        }
        """

    else:
        if width > 194 or height > 281:
            raise ValueError(
                "Label does not fit on A4"
            )

        page = "@page { size: A4; margin: 8mm; }"

        layout = """
        .label {
            display: inline-block;
            vertical-align: top;
            break-inside: avoid;
            outline: 0.1mm solid #bbb;
        }
        """

    css = f"""
    {page}

    html, body {{
        margin: 0;
        padding: 0;
        font-size: 0;
        line-height: 0;
    }}

    .label {{
        width: {width}mm;
        height: {height}mm;
        margin: 0;
        padding: 0;
        overflow: hidden;
    }}

    img {{
        display: block;
        width: {width}mm;
        height: {height}mm;
        image-rendering: pixelated;
    }}

    {layout}
    """

    html = (
        "<html><head><style>"
        + css
        + "</style></head><body>"
        + "".join(elements)
        + "</body></html>"
    )

    document = HTML(
        string=html,
        url_fetcher=fetcher,
    ).render()

    if paper == "roll":
        expected = len(rendered) * copies

        if len(document.pages) != expected:
            raise ValueError(
                "Unexpected PDF page count"
            )

    return document.write_pdf()
