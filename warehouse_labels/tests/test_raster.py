import unittest

from dataclasses import replace
from io import BytesIO
from zipfile import ZipFile

from PIL import Image, ImageChops

from warehouse_labels.services.labels import Label

from warehouse_labels.rendering.raster import (
    RasterOptions,
    DIRECTIONS,
    render_label,
)

from warehouse_labels.rendering.output import (
    render_batch,
    export_png,
    export_pdf,
    export_zpl,
)


LABEL = Label(
    title="DEMO-R01",
    description="Demo",
    code="DEMO-001",
)


class TestRaster(unittest.TestCase):

    def assert_centered(self, result):
        left, top, right, bottom = (
            result.geometry["blocks"]["barcode"]
        )

        self.assertLessEqual(
            abs(
                left + right
                - result.image.width
            ),
            1,
        )

    def assert_inside(self, result):
        left, top, right, bottom = (
            result.geometry["content_box"]
        )

        for box in (
            result.geometry["blocks"].values()
        ):
            self.assertGreaterEqual(
                box[0], left
            )
            self.assertGreaterEqual(
                box[1], top
            )
            self.assertLessEqual(
                box[2], right
            )
            self.assertLessEqual(
                box[3], bottom
            )

    def test_resolutions_and_dimensions(self):
        for dpi in (180, 203, 300, 600):
            for width, height in (
                (50, 25),
                (70, 35),
                (100, 50),
            ):
                with self.subTest(
                    dpi=dpi,
                    width=width,
                    height=height,
                ):
                    options = RasterOptions(
                        width_mm=width,
                        height_mm=height,
                        dpi=dpi,
                    )

                    result = render_label(
                        LABEL, options
                    )

                    self.assertEqual(
                        result.image.size,
                        (
                            round(width * dpi / 25.4),
                            round(height * dpi / 25.4),
                        ),
                    )

                    self.assert_centered(result)
                    self.assert_inside(result)

    def test_all_arrow_directions(self):
        for direction in DIRECTIONS:
            for position in ("Left", "Right"):
                for symbology in ("Code128", "QR"):
                    with self.subTest(
                        direction=direction,
                        position=position,
                        symbology=symbology,
                    ):
                        result = render_label(
                            LABEL,
                            RasterOptions(
                                width_mm=70,
                                height_mm=35,
                                symbology=symbology,
                                arrow_direction=direction,
                                arrow_position=position,
                            ),
                        )

                        self.assert_centered(result)
                        self.assert_inside(result)

                        self.assertIsNotNone(
                            result.geometry["arrow_box"]
                        )

    def test_asymmetric_margins(self):
        result = render_label(
            LABEL,
            RasterOptions(
                width_mm=70,
                margin_left_mm=1,
                margin_right_mm=4,
            ),
        )

        self.assert_centered(result)
        self.assert_inside(result)

    def test_narrow_tape_text(self):
        for height in (6, 9):
            with self.subTest(height=height):
                result = render_label(
                    LABEL,
                    RasterOptions(
                        width_mm=50,
                        height_mm=height,
                        dpi=180,
                        margin_top_mm=1.5,
                        margin_bottom_mm=1.5,
                        symbology="None",
                        show_description=False,
                        title_font_pt=5,
                    ),
                )

                self.assert_inside(result)

                self.assertNotIn(
                    "barcode",
                    result.geometry["blocks"],
                )

    def test_tape_code128(self):
        for height in (12, 18, 24):
            with self.subTest(height=height):
                result = render_label(
                    LABEL,
                    RasterOptions(
                        width_mm=70,
                        height_mm=height,
                        dpi=180,
                        margin_top_mm=1.5,
                        margin_bottom_mm=1.5,
                        show_description=False,
                        title_font_pt=7,
                    ),
                )

                self.assert_centered(result)
                self.assert_inside(result)

    def test_compact_qr(self):
        result = render_label(
            LABEL,
            RasterOptions(
                width_mm=30,
                height_mm=15,
                symbology="QR",
                show_description=False,
                title_font_pt=6,
            ),
        )

        self.assert_centered(result)
        self.assert_inside(result)

    def test_text_overflow_rejected(self):
        label = Label(
            title="A" * 200,
            description="",
            code="DEMO",
        )

        with self.assertRaises(ValueError):
            render_label(
                label, RasterOptions()
            )

    def test_barcode_overflow_rejected(self):
        label = Label(
            title="Demo",
            description="",
            code="A" * 200,
        )

        with self.assertRaises(ValueError):
            render_label(
                label, RasterOptions()
            )

    def test_arrow_overflow_rejected(self):
        with self.assertRaises(ValueError):
            render_label(
                LABEL,
                RasterOptions(
                    arrow_direction="Right",
                    arrow_size_mm=100,
                ),
            )

    def test_invalid_dimensions(self):
        for values in (
            {"width_mm": 0},
            {"height_mm": 0},
            {"dpi": 72},
            {"width_mm": float("nan")},
            {"margin_left_mm": -1},
            {"symbology": "Unknown"},
        ):
            with self.subTest(values=values):
                with self.assertRaises(ValueError):
                    RasterOptions(**values)

    def test_unicode(self):
        label = Label(
            title="Ölfilter",
            description="Prüfung",
            code="DEMO-Ö",
        )

        with self.assertRaises(ValueError):
            render_label(
                label, RasterOptions()
            )

        result = render_label(
            label,
            RasterOptions(symbology="QR"),
        )

        self.assert_centered(result)

    def test_png_identical_pixels(self):
        result = render_label(
            LABEL, RasterOptions()
        )

        content, extension, mime = export_png(
            [result]
        )

        decoded = Image.open(
            BytesIO(content)
        ).convert("1")

        self.assertEqual(extension, "png")
        self.assertEqual(mime, "image/png")

        self.assertEqual(
            decoded.size,
            result.image.size,
        )

        self.assertEqual(
            decoded.convert("L").tobytes(),
            result.image.convert("L").tobytes(),
        )

        self.assertIsNone(
            ImageChops.difference(
                decoded.convert("L"),
                result.image.convert("L"),
            ).getbbox()
        )

    def test_png_batch(self):
        result = render_label(
            LABEL, RasterOptions()
        )

        content, extension, mime = export_png(
            [result, result],
            copies=3,
        )

        self.assertEqual(extension, "zip")

        with ZipFile(
            BytesIO(content)
        ) as archive:
            self.assertEqual(
                len(archive.namelist()), 6
            )

            for name in archive.namelist():
                self.assertEqual(
                    archive.read(name),
                    result.png(),
                )

    def test_zpl_identical_pixels(self):
        for width in (50, 51, 70):
            with self.subTest(width=width):
                result = render_label(
                    LABEL,
                    RasterOptions(
                        width_mm=width
                    ),
                )

                zpl = export_zpl(
                    [result]
                ).decode("ascii")

                graphic = next(
                    line
                    for line in zpl.splitlines()
                    if line.startswith("^GFA,")
                )

                _, total, used, stride, data = (
                    graphic.split(",", 4)
                )

                raw = bytes.fromhex(data)

                self.assertEqual(
                    len(raw), int(total)
                )

                self.assertEqual(total, used)

                stride = int(stride)

                for y in range(
                    result.image.height
                ):
                    for x in range(
                        stride * 8
                    ):
                        bit = (
                            raw[y * stride + x // 8]
                            >> (7 - x % 8)
                        ) & 1

                        expected = (
                            int(
                                result.image.getpixel(
                                    (x, y)
                                ) == 0
                            )
                            if x < result.image.width
                            else 0
                        )

                        self.assertEqual(
                            bit, expected
                        )

    def test_zpl_injection(self):
        label = Label(
            title="^XA^XZ",
            description="",
            code="DEMO^XZ",
        )

        result = render_label(
            label, RasterOptions()
        )

        zpl = export_zpl([result])

        self.assertEqual(
            zpl.count(b"^XA"), 1
        )

        self.assertEqual(
            zpl.count(b"^XZ"), 1
        )

    def test_pdf_output(self):
        result = render_label(
            LABEL, RasterOptions()
        )

        for paper in ("roll", "A4"):
            with self.subTest(paper=paper):
                content = export_pdf(
                    [result, result],
                    copies=2,
                    paper=paper,
                )

                self.assertTrue(
                    content.startswith(b"%PDF")
                )

                self.assertIn(
                    b"/Subtype /Image",
                    content,
                )

    def test_batch_limit(self):
        with self.assertRaises(ValueError):
            render_batch(
                [(LABEL, RasterOptions())] * 501
            )

        with self.assertRaises(ValueError):
            render_batch(
                [(LABEL, RasterOptions())],
                copies=501,
            )

    def test_large_batch(self):
        options = RasterOptions(
            width_mm=50,
            height_mm=9,
            dpi=180,
            symbology="None",
            show_description=False,
        )

        results = render_batch(
            [(LABEL, options)] * 120
        )

        self.assertEqual(
            len(results), 120
        )

        content, extension, mime = export_png(
            results
        )

        with ZipFile(
            BytesIO(content)
        ) as archive:
            self.assertEqual(
                len(archive.namelist()), 120
            )


if __name__ == "__main__":
    unittest.main()
