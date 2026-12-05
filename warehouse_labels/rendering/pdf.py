import base64

from html import escape
from weasyprint import HTML

try:
    from weasyprint.urls import URLFetcher
except ImportError:
    from weasyprint import URLFetcher

from warehouse_labels.services.labels import validate_batch
from warehouse_labels.rendering.symbols import render_symbol


def render_pdf(labels, options):
    validate_batch(labels, options)

    width = options.width
    height = options.height

    fragments = []

    for label in labels:
        image, image_width, image_height = render_symbol(
            label, options
        )

        encoded = base64.b64encode(image).decode("ascii")

        style = f"width:{image_width:.4f}mm;"

        if image_height:
            style += f"height:{image_height:.4f}mm;"
        else:
            style += "height:auto;"

        fragment = f"""
        <div class="label">
            <div class="title">{escape(label.title)}</div>
            <div class="description">{escape(label.description)}</div>
            <img style="{style}"
                 src="data:image/png;base64,{encoded}">
        </div>
        """

        fragments.extend([fragment] * options.copies)

    if options.paper == "roll":
        page_css = f"""
            @page {{
                size: {width}mm {height}mm;
                margin: 0;
            }}
            .label {{
                break-after: page;
            }}
            .label:last-child {{
                break-after: auto;
            }}
        """
    else:
        page_css = """
            @page {
                size: A4;
                margin: 8mm;
            }
            .label {
                display: inline-block;
                vertical-align: top;
                break-inside: avoid;
                outline: 0.15mm solid #bbb;
            }
        """

    source = f"""
    <!doctype html>
    <html>
    <head>
    <meta charset="utf-8">
    <style>
        {page_css}

        body {{
            margin: 0;
            font-family: sans-serif;
            font-size: 0;
        }}

        .label {{
            box-sizing: border-box;
            width: {width}mm;
            height: {height}mm;
            padding: 1mm 2mm;
            overflow: hidden;
        }}

        .title {{
            font-size: 8pt;
            font-weight: bold;
            line-height: 1.1;
            height: 6mm;
            overflow-wrap: anywhere;
            overflow: hidden;
        }}

        .description {{
            font-size: 6.5pt;
            line-height: 1.1;
            height: 5mm;
            overflow-wrap: anywhere;
            overflow: hidden;
        }}

        img {{
            display: block;
            margin: 0.5mm auto 0;
        }}
    </style>
    </head>
    <body>{''.join(fragments)}</body>
    </html>
    """

    class LocalOnlyFetcher(URLFetcher):
        def __call__(self, url, *args, **kwargs):
            if not url.startswith("data:image/png;base64,"):
                raise ValueError(
                    "External resources are not permitted"
                )

            return super().__call__(url, *args, **kwargs)

    local_only_fetcher = LocalOnlyFetcher()

    document = HTML(
        string=source,
        url_fetcher=local_only_fetcher,
    ).render()

    if options.paper == "roll":
        expected = len(labels) * options.copies

        if len(document.pages) != expected:
            raise ValueError(
                f"Expected {expected} pages, got {len(document.pages)}"
            )

    return document.write_pdf()
