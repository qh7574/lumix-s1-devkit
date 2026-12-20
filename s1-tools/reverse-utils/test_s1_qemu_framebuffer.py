"""Small format/stride/size checks for manually specified guest frames."""
import unittest
from s1_qemu_framebuffer import FrameLayout, as_ppm, decode_rgb


class FramebufferTests(unittest.TestCase):
    def test_rgb565_primaries_and_row_padding(self):
        layout = FrameLayout(0x1000000, 3, 2, 8, "RGB565LE")
        raw = bytes.fromhex("00f8e0071f00aabbffff00000000ccdd")
        self.assertEqual(decode_rgb(raw, layout), bytes((255, 0, 0, 0, 255, 0, 0, 0, 255, 255, 255, 255, 0, 0, 0, 0, 0, 0)))

    def test_rgb888_ppm_is_exact(self):
        layout = FrameLayout(0x8000, 2, 1, 8, "RGB888")
        self.assertEqual(as_ppm(bytes((1, 2, 3, 4, 5, 6, 9, 9)), layout), b"P6\n2 1\n255\n\x01\x02\x03\x04\x05\x06")

    def test_bgrx_channel_order(self):
        layout = FrameLayout(0, 1, 1, 4, "BGRX8888")
        self.assertEqual(decode_rgb(bytes((1, 2, 3, 99)), layout), bytes((3, 2, 1)))

    def test_invalid_bounds_reject(self):
        for layout in (FrameLayout(0, 0, 1, 2, "RGB565LE"), FrameLayout(0, 2, 1, 3, "RGB565LE"), FrameLayout(0xffffffff, 1, 1, 2, "RGB565LE"), FrameLayout(0, 4096, 4096, 65536, "RGB565LE")):
            with self.assertRaises(ValueError):
                layout.validate()
        with self.assertRaises(ValueError):
            decode_rgb(b"", FrameLayout(0, 1, 1, 2, "RGB565LE"))


if __name__ == "__main__":
    unittest.main()
