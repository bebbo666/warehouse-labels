from io import BytesIO

import barcode
import qrcode

from barcode.writer import ImageWriter


def mm_to_dots(value, dpi):
    return round(value * dpi / 25.4)


def code128_modules(code):
    pattern = barcode.get("code128", code).build()[0]
    return len(pattern)


def code128_geometry(code, width, dpi):
    modules = code128_modules(code)

    # Minimum ten modules of quiet zone on each side.
    available = mm_to_dots(width - 4, dpi)

    module_dots = min(
        max(2, mm_to_dots(0.254, dpi)),
        available // (modules + 20),
    )

    if module_dots < 2:
        raise ValueError(
            "Barcode is too wide. Use a larger label or QR."
        )

    module_mm = module_dots * 25.4 / dpi
    quiet_mm = module_mm * 10

    return module_dots, module_mm, quiet_mm


def make_qr(code):
    qr = qrcode.QRCode(
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=8,
        border=4,
    )

    qr.add_data(code)
    qr.make(fit=True)

    return qr


def qr_geometry(code, width, height, dpi):
    qr = make_qr(code)

    modules = qr.modules_count + 8
    available_mm = min(width - 4, height - 14)

    module_dots = min(
        8,
        mm_to_dots(available_mm, dpi) // modules,
    )

    if module_dots < 3:
        raise ValueError(
            "QR code is too dense for this label size"
        )

    return qr, module_dots


def render_symbol(label, options):
    buffer = BytesIO()

    if options.symbology == "code128":
        _, module_mm, quiet_mm = code128_geometry(
            label.code,
            options.width,
            options.dpi,
        )

        barcode.get(
            "code128",
            label.code,
            writer=ImageWriter(),
        ).write(
            buffer,
            options={
                "module_width": module_mm,
                "module_height": 8,
                "quiet_zone": quiet_mm,
                "write_text": False,
                "dpi": options.dpi,
            },
        )

        width = (
            code128_modules(label.code) * module_mm
            + 2 * quiet_mm
        )

        return buffer.getvalue(), width, None

    qr, module_dots = qr_geometry(
        label.code,
        options.width,
        options.height,
        options.dpi,
    )

    qr.box_size = module_dots
    qr.make_image().save(buffer, format="PNG")

    size = (
        (qr.modules_count + 8)
        * module_dots
        * 25.4
        / options.dpi
    )

    return buffer.getvalue(), size, size
