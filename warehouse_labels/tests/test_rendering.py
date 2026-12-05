import unittest

from warehouse_labels.services.labels import (
    Label,
    LabelOptions,
    validate_batch,
)

from warehouse_labels.rendering.pdf import render_pdf
from warehouse_labels.rendering.zpl import (
    render_zpl,
    zpl_escape,
)
from warehouse_labels.rendering.symbols import render_symbol


class TestRendering(unittest.TestCase):

    def setUp(self):
        self.labels = [
            Label("DEMO-001", "Synthetic test item", "DEMO-001"),
            Label("DEMO-002", "Synthetic test item", "DEMO-002"),
        ]

    def assert_pdf_contains_images(self, content):
        self.assertIn(
            b"/Subtype /Image",
            content,
            "PDF does not contain embedded barcode images",
        )

    def test_all_rendering_configurations(self):
        for symbology in ("code128", "qr"):
            for paper in ("roll", "A4"):
                for dpi in (203, 300):
                    for width, height in ((50, 25), (70, 35)):
                        with self.subTest(
                            symbology=symbology,
                            paper=paper,
                            dpi=dpi,
                            size=(width, height),
                        ):
                            options = LabelOptions(
                                width=width,
                                height=height,
                                copies=2,
                                dpi=dpi,
                                symbology=symbology,
                                paper=paper,
                            )

                            pdf = render_pdf(
                                self.labels, options
                            )

                            zpl = render_zpl(
                                self.labels, options
                            )

                            self.assertTrue(
                                pdf.startswith(b"%PDF-")
                            )

                            self.assert_pdf_contains_images(pdf)


                            self.assertEqual(
                                zpl.count(b"^XA"), 2
                            )

                            self.assertEqual(
                                zpl.count(b"^XZ"), 2
                            )

                            self.assertEqual(
                                zpl.count(b"^PQ2"), 2
                            )

                            self.assertIn(
                                b"^BCN"
                                if symbology == "code128"
                                else b"^BQN",
                                zpl,
                            )

    def test_invalid_options(self):
        cases = [
            {"width": 0},
            {"height": 10},
            {"dpi": 600},
            {"copies": 0},
            {"copies": 101},
            {"copies": True},
            {"symbology": "invalid"},
            {"paper": "invalid"},
        ]

        for case in cases:
            with self.subTest(case=case):
                with self.assertRaises(ValueError):
                    LabelOptions(**case)

    def test_batch_limit(self):
        with self.assertRaises(ValueError):
            validate_batch(
                self.labels * 251,
                LabelOptions(),
            )

    def test_empty_batch(self):
        with self.assertRaises(ValueError):
            validate_batch([], LabelOptions())

    def test_control_characters(self):
        with self.assertRaises(ValueError):
            validate_batch(
                [Label("Test", "", "ABC\n123")],
                LabelOptions(),
            )

    def test_unicode_code128_rejected(self):
        with self.assertRaises(ValueError):
            validate_batch(
                [Label("Test", "", "ABC-äöü")],
                LabelOptions(),
            )

    def test_unicode_qr(self):
        result = render_pdf(
            [Label("Test", "Unicode", "ABC-äöü")],
            LabelOptions(symbology="qr"),
        )

        self.assertTrue(result.startswith(b"%PDF-"))

    def test_oversized_code128(self):
        with self.assertRaises(ValueError):
            render_symbol(
                Label("Test", "", "A" * 150),
                LabelOptions(width=30),
            )

    def test_zpl_escaping(self):
        value = "^XZ^XA~JA"

        escaped = zpl_escape(value)

        self.assertNotIn("^", escaped)
        self.assertNotIn("~", escaped)

        self.assertEqual(
            escaped,
            "_5E_58_5A_5E_58_41_7E_4A_41",
        )

    def test_zpl_command_injection(self):
        result = render_zpl(
            [Label("^XZ^XA", "~JA", "DEMO-001")],
            LabelOptions(),
        )

        self.assertEqual(result.count(b"^XA"), 1)
        self.assertEqual(result.count(b"^XZ"), 1)
        self.assertNotIn(b"~JA", result)


if __name__ == "__main__":
    unittest.main()
