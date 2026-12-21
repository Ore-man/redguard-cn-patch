from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont

class MixedFont:
    def __init__(self, primary_path, fallback_path, size):
        self.primary_path = primary_path
        self.fallback_path = fallback_path
        self.primary = ImageFont.truetype(primary_path, size)
        self.fallback = ImageFont.truetype(fallback_path, size)
        self.pcmap = TTFont(primary_path).getBestCmap()
        self.fcmap = TTFont(fallback_path).getBestCmap()

    def font_for(self, ch):
        if ord(ch) in self.pcmap:
            return self.primary
        if ord(ch) in self.fcmap:
            return self.fallback
        return self.primary

    def width(self, text):
        return sum(self.font_for(ch).getlength(ch) for ch in text)

    def height(self):
        a, d = self.primary.getmetrics()
        return a + d

    def draw_centered(self, draw, center, text, fill):
        font0 = self.primary
        a, d = font0.getmetrics()
        baseline = center[1] + (a - d) / 2
        x = center[0] - self.width(text) / 2
        for ch in text:
            f = self.font_for(ch)
            draw.text((x, baseline), ch, font=f, fill=fill, anchor="ls")
            x += f.getlength(ch)


def fit_size(primary_path, fallback_path, text, max_w, max_h, start_size, min_size=8):
    size = start_size
    while size >= min_size:
        mf = MixedFont(primary_path, fallback_path, size)
        if mf.width(text) <= max_w and mf.height() <= max_h:
            return size
        size -= 1
    return min_size


def fit_size_vertical(primary_path, fallback_path, text, max_w, max_h, start_size, min_size=8):
    n = max(1, len(text))
    size = start_size
    while size >= min_size:
        mf = MixedFont(primary_path, fallback_path, size)
        if all(mf.font_for(ch).getlength(ch) <= max_w for ch in text) and n * size * 1.05 <= max_h:
            return size
        size -= 1
    return min_size


def draw_vertical_centered(draw, center, text, size, fill, primary_path, fallback_path):
    mf = MixedFont(primary_path, fallback_path, size)
    n = len(text)
    spacing = size * 1.05
    start = center[1] - (n - 1) * spacing / 2
    for i, ch in enumerate(text):
        mf.draw_centered(draw, (center[0], start + i * spacing), ch, fill)
