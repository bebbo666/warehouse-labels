from warehouse_labels.services.labels import validate_batch

from warehouse_labels.rendering.symbols import (
    mm_to_dots,
    code128_geometry,
    qr_geometry,
)


def zpl_escape(value):
    return "".join(
        f"_{byte:02X}"
        for byte in value.encode("utf-8")
    )


def render_zpl(labels, options):
    validate_batch(labels, options)

    def mm(value):
        return mm_to_dots(value, options.dpi)

    width = mm(options.width)
    height = mm(options.height)

    output = []

    for label in labels:
        code = zpl_escape(label.code)

        header = (
            "^XA\n"
            "^CI28\n"
            f"^PW{width}\n"
            f"^LL{height}\n"
            f"^FO{mm(2)},{mm(1)}"
            f"^A0N,{mm(2.5)},{mm(2.5)}"
            f"^FB{width-mm(4)},2,0,L,0"
            f"^FH_^FD{zpl_escape(label.title)}^FS\n"
            f"^FO{mm(2)},{mm(7)}"
            f"^A0N,{mm(1.8)},{mm(1.8)}"
            f"^FB{width-mm(4)},2,0,L,0"
            f"^FH_^FD{zpl_escape(label.description)}^FS\n"
        )

        if options.symbology == "code128":
            module_dots, _, quiet_mm = code128_geometry(
                label.code,
                options.width,
                options.dpi,
            )

            symbol = (
                f"^FO{mm(2+quiet_mm)},{mm(13)}"
                f"^BY{module_dots},2,{mm(8)}"
                f"^BCN,{mm(8)},N,N,N,A"
                f"^FH_^FD{code}^FS\n"
            )

        else:
            _, module_dots = qr_geometry(
                label.code,
                options.width,
                options.height,
                options.dpi,
            )

            symbol = (
                f"^FO{mm(2)+4*module_dots},"
                f"{mm(12)+4*module_dots}"
                f"^BQN,2,{module_dots}"
                f"^FH_^FDMA,{code}^FS\n"
            )

        output.append(
            header
            + symbol
            + f"^PQ{options.copies}\n"
            + "^XZ\n"
        )

    return "".join(output).encode("ascii")
