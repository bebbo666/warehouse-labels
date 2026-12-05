import unittest
from PIL import Image
from warehouse_labels.rendering.raster import RasterOptions, RenderedLabel
from warehouse_labels.rendering.calibration import calibrate

class TestCalibration(unittest.TestCase):
    def test_rotation_and_offset(self):
        o = RasterOptions(width_mm=70,height_mm=24,dpi=180)
        image = Image.new("1", (o.width_px,o.height_px),1)
        image.putpixel((100,80),0)
        result = calibrate(RenderedLabel(image,{},o),90,0,-4)
        self.assertEqual(result.image.size,(o.height_px,o.width_px))
        self.assertEqual(result.image.histogram()[0],1)
        self.assertEqual(result.image.getpixel((52,o.width_px-101)),0)
        self.assertEqual(result.options.width_mm,24)
    def test_clipping_rejected(self):
        o = RasterOptions(width_mm=70,height_mm=24,dpi=180)
        image = Image.new("1",(o.width_px,o.height_px),1)
        image.putpixel((0,0),0)
        with self.assertRaises(ValueError):
            calibrate(RenderedLabel(image,{},o),90,0,-4)
