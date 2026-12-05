from dataclasses import dataclass


@dataclass(frozen=True)
class Label:
    title: str
    description: str
    code: str


@dataclass(frozen=True)
class LabelOptions:
    width: int = 50
    height: int = 25
    copies: int = 1
    dpi: int = 300
    symbology: str = "code128"
    paper: str = "roll"

    def __post_init__(self):
        for field in ("width", "height", "copies", "dpi"):
            if type(getattr(self, field)) is not int:
                raise ValueError(f"{field} must be an integer")

        if not 30 <= self.width <= 190:
            raise ValueError("Width must be between 30 and 190 mm")

        if not 25 <= self.height <= 150:
            raise ValueError("Height must be between 25 and 150 mm")

        if not 1 <= self.copies <= 100:
            raise ValueError("Copies must be between 1 and 100")

        if self.dpi not in (203, 300):
            raise ValueError("Unsupported resolution")

        if self.symbology not in ("code128", "qr"):
            raise ValueError("Unsupported symbology")

        if self.paper not in ("roll", "A4"):
            raise ValueError("Unsupported paper format")


def validate_batch(labels, options):
    if not labels:
        raise ValueError("No labels selected")

    if len(labels) * options.copies > 500:
        raise ValueError("Maximum 500 labels per request")

    for label in labels:
        if not label.code or len(label.code.encode("utf-8")) > 256:
            raise ValueError("Invalid barcode payload")

        if any(ord(char) < 32 or ord(char) == 127 for char in label.code):
            raise ValueError("Control characters are not supported")

        if options.symbology == "code128" and not label.code.isascii():
            raise ValueError("Use QR for non-ASCII barcode payloads")
