"""Lossless, device-specific transformation; never modifies download layouts."""
from dataclasses import replace
from math import isfinite
from PIL import Image, ImageOps
from warehouse_labels.rendering.raster import RenderedLabel


def calibrate(label, rotation, x_mm, y_mm):
    if rotation not in (0, 90, 180, 270):
        raise ValueError("Invalid print rotation")
    if not all(isfinite(v) and abs(v) <= 30 for v in (x_mm, y_mm)):
        raise ValueError("Invalid print offset")
    image = label.image.convert("1")
    x, y = (round(v * label.options.dpi / 25.4) for v in (x_mm, y_mm))
    box = ImageOps.invert(image.convert("L")).getbbox()
    if box and not (0 <= box[0]+x and 0 <= box[1]+y and box[2]+x <= image.width and box[3]+y <= image.height):
        raise ValueError("Print calibration would clip content")
    shifted = Image.new("1", image.size, 1)
    shifted.paste(image, (x, y))
    if rotation:
        shifted = shifted.transpose({90: Image.Transpose.ROTATE_90, 180: Image.Transpose.ROTATE_180, 270: Image.Transpose.ROTATE_270}[rotation])
    options = label.options
    if rotation in (90, 270):
        options = replace(options, width_mm=options.height_mm, height_mm=options.width_mm, margin_left_mm=0, margin_right_mm=0, margin_top_mm=0, margin_bottom_mm=0)
    return RenderedLabel(shifted, {}, options)
