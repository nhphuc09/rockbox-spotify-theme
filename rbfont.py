"""Convert a TTF into a Rockbox RB12 .fnt (4-bit anti-aliased, like tools/convttf.c),
and read one back (used to render faithful previews and to verify the files).

Format (little-endian), as written by Rockbox's convttf:
  "RB12", u16 maxwidth, u16 height, u16 ascent, u16 depth(1 = 4bpp),
  u32 firstchar, u32 defaultchar, u32 size, u32 nbits, u32 noffset, u32 nwidth,
  bitmap bytes, pad (2 or 4), offsets (u16 if nbits < 0xFFDB else u32), widths (u8).
  4bpp glyphs: width x height, row-major, first pixel in the low nibble,
  nibble 0 = full ink, 15 = background.
"""
import struct
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont

LONG_OFFSET_LIMIT = 0xFFDB

VIETNAMESE_RANGES = [
    (0x20, 0x7E), (0xA0, 0x24F),          # ASCII, Latin-1, Latin Extended A/B (Ơ ơ Ư ư Đ đ)
    (0x1E00, 0x1EFF),                     # Latin Extended Additional (all Vietnamese tones)
    (0x2010, 0x2026), (0x20AB, 0x20AC),   # dashes, quotes, ellipsis, ₫, €
]


def make_fnt(ttf_path, size, weight, out_path, ranges=VIETNAMESE_RANGES, default=0x3F):
    font = ImageFont.truetype(ttf_path, size)
    font.set_variation_by_name(weight)
    cmap = TTFont(ttf_path).getBestCmap()
    ascent, descent = font.getmetrics()
    height = ascent + descent

    codes = sorted({c for a, b in ranges for c in range(a, b + 1) if c in cmap})
    first, last = codes[0], codes[-1]
    glyphs = {}
    for c in codes:
        ch = chr(c)
        w = max(1, round(font.getlength(ch)))
        img = Image.new("L", (w, height), 0)
        ImageDraw.Draw(img).text((0, 0), ch, font=font, fill=255, anchor="la")
        glyphs[c] = (w, img)
    return write_fnt(glyphs, height, ascent, out_path, default)


def write_fnt(glyphs, height, ascent, out_path, default=0x3F):
    """glyphs: {codepoint: (width, L image width x height, 255 = ink)}."""
    codes = sorted(glyphs)
    first, last = codes[0], codes[-1]
    if default not in glyphs:
        default = first
    bits = bytearray()
    offsets, widths = {}, {}
    order = [default] + [c for c in codes if c != default]
    for c in order:
        w, img = glyphs[c]
        offsets[c], widths[c] = len(bits), w
        px = img.tobytes()
        packed = bytearray()
        for i in range(0, len(px), 2):
            lo = (255 - px[i] + 8) // 17
            hi = (255 - px[i + 1] + 8) // 17 if i + 1 < len(px) else 0
            packed.append(lo | (hi << 4))
        bits += packed

    size_slots = last - first + 1
    nbits = len(bits)
    long_off = nbits >= LONG_OFFSET_LIMIT
    out = bytearray(struct.pack("<4sHHHHIIIIII", b"RB12", max(widths.values()), height, ascent, 1,
                                first, default, size_slots, nbits, size_slots, size_slots))
    out += bits
    align = 4 if long_off else 2
    while len(out) % align:
        out.append(0)
    fmt = "<I" if long_off else "<H"
    for c in range(first, last + 1):
        out += struct.pack(fmt, offsets.get(c, offsets[default]))
    for c in range(first, last + 1):
        out.append(widths.get(c, widths[default]))
    with open(out_path, "wb") as f:
        f.write(out)
    return {"height": height, "ascent": ascent, "glyphs": len(codes), "bytes": len(out),
            "range": (first, last), "long_offsets": long_off}


class RBFont:
    """Minimal reader mirroring firmware/font.c, for previews and verification."""

    def __init__(self, path):
        data = open(path, "rb").read()
        (magic, self.maxwidth, self.height, self.ascent, self.depth, self.first, self.default,
         self.size, nbits, noffset, nwidth) = struct.unpack_from("<4sHHHHIIIIII", data, 0)
        assert magic == b"RB12" and self.depth == 1 and noffset == nwidth == self.size
        pos = 36
        self.bits = data[pos:pos + nbits]
        pos += nbits
        long_off = nbits >= LONG_OFFSET_LIMIT
        align = 4 if long_off else 2
        pos = (pos + align - 1) & ~(align - 1)
        fmt = "<%d%s" % (self.size, "I" if long_off else "H")
        self.offsets = struct.unpack_from(fmt, data, pos)
        pos += struct.calcsize(fmt)
        self.widths = data[pos:pos + self.size]
        assert pos + self.size == len(data), "trailing bytes"

    def _slot(self, c):
        if not (self.first <= c < self.first + self.size):
            c = self.default
        return c - self.first

    def width(self, ch):
        return self.widths[self._slot(ord(ch))]

    def glyph(self, ch):
        i = self._slot(ord(ch))
        w, off = self.widths[i], self.offsets[i]
        n = w * self.height
        raw = self.bits[off:off + (n + 1) // 2]
        px = bytearray(n)
        for k in range(n):
            nib = (raw[k // 2] >> (4 * (k % 2))) & 0xF
            px[k] = 255 - nib * 17
        return Image.frombytes("L", (w, self.height), bytes(px))

    def text_width(self, s):
        return sum(self.width(ch) for ch in s)

    def draw(self, img, xy, s, colour, align="l", clip=None):
        """Blend text onto an RGB image. align: l, r (x is right edge) or c (x is centre)."""
        x, y = xy
        tw = self.text_width(s)
        if align == "r":
            x -= tw
        elif align == "c":
            x -= tw // 2
        solid = Image.new("RGB", (1, 1), colour)
        for ch in s:
            g = self.glyph(ch)
            if clip is None or x < clip:
                if clip is not None and x + g.width > clip:
                    g = g.crop((0, 0, clip - x, g.height))
                img.paste(solid.resize(g.size), (x, y), g)
            x += self.width(ch)
