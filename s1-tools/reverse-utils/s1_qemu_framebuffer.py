"""Decode an explicitly supplied raw guest framebuffer contract.

No S1 address, geometry, format, display ABI, or frame is inferred here.
The caller must obtain the bytes from the running guest and supply its layout.
This module uses only the Python standard library.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class FrameLayout:
    address: int
    width: int
    height: int
    stride: int
    pixel_format: str

    def validate(self):
        sizes = {"RGB565LE": 2, "RGB888": 3, "BGRX8888": 4}
        if self.pixel_format not in sizes:
            raise ValueError("Unsupported pixel format")
        if not 1 <= self.width <= 4096 or not 1 <= self.height <= 4096:
            raise ValueError("Frame dimensions must be in 1..4096")
        if not 0 <= self.address < 2**32:
            raise ValueError("Address must fit in 32 bits")
        if not self.width * sizes[self.pixel_format] <= self.stride <= 65536:
            raise ValueError("Stride is smaller than a row or exceeds 65536")
        if self.byte_length > 32 * 1024 * 1024 or self.address + self.byte_length > 2**32:
            raise ValueError("Frame exceeds the bounded read size or address space")

    @property
    def byte_length(self):
        return self.stride * self.height


def decode_rgb(raw: bytes, layout: FrameLayout) -> bytes:
    """Return top-to-bottom RGB bytes, ignoring row padding."""
    layout.validate()
    if len(raw) != layout.byte_length:
        raise ValueError("Raw data length does not match framebuffer contract")
    output = bytearray(layout.width * layout.height * 3)
    destination = 0
    for y in range(layout.height):
        row = raw[y * layout.stride:(y + 1) * layout.stride]
        if layout.pixel_format == "RGB888":
            count = layout.width * 3
            output[destination:destination + count] = row[:count]
            destination += count
            continue
        for x in range(layout.width):
            if layout.pixel_format == "RGB565LE":
                pixel = int.from_bytes(row[x * 2:x * 2 + 2], "little")
                r, g, b = (pixel >> 11) & 31, (pixel >> 5) & 63, pixel & 31
                rgb = ((r << 3) | (r >> 2), (g << 2) | (g >> 4), (b << 3) | (b >> 2))
            else:
                b, g, r, _ = row[x * 4:x * 4 + 4]
                rgb = (r, g, b)
            output[destination:destination + 3] = bytes(rgb)
            destination += 3
    return bytes(output)


def as_ppm(raw: bytes, layout: FrameLayout) -> bytes:
    return f"P6\n{layout.width} {layout.height}\n255\n".encode("ascii") + decode_rgb(raw, layout)
