import time

import numpy as np
import pytest

from calab import assets_path
from calab.renderers import get_renderer
from calab.renderers.glyph import GlyphAtlas


def test_atlas_space_is_empty():
    a = GlyphAtlas(assets_path("ComicMono.ttf"), 8, 16)
    assert a.bitmaps.shape[1:] == (16, 8)
    assert a.bitmaps[a.chars.index(" ")].sum() == 0
    assert a.bitmaps[a.chars.index("@")].sum() > 10


def test_hq_pixel_size():
    assert get_renderer("hq").pixel_size(10, 5) == (80, 80)


def _cell(draw):
    img = np.zeros((16, 8), np.uint8)
    draw(img)
    return np.repeat(img[:, :, None], 3, axis=2)


def test_hq_recognizes_strokes():
    r = get_renderer("hq", color=False)

    def vertical(i):
        i[1:15, 3:5] = 255

    def horizontal(i):
        i[7:9, :] = 255

    def diagonal(i):
        for y in range(16):
            x = max(0, 7 - y // 2)
            i[y, max(0, x - 1) : x + 1] = 255

    assert r.render(_cell(vertical)).chars[0, 0] in "|!lI1"
    assert r.render(_cell(horizontal)).chars[0, 0] in "-~=+"
    assert r.render(_cell(diagonal)).chars[0, 0] in "/"


def test_hq_brighter_cells_get_denser_glyphs():
    r = get_renderer("hq", color=False)
    a = r.atlas
    cov = {c: a.bitmaps[a.chars.index(c)].mean() for c in a.chars}
    # degradê horizontal: o contraste por quadro não apaga a diferença entre células
    img = np.repeat(np.linspace(0, 255, 8 * 8).astype(np.uint8)[None, :], 16, axis=0)
    chars = r.render(np.repeat(img[:, :, None], 3, axis=2)).chars[0]
    coverage = [cov[c] for c in chars]
    assert coverage[0] == 0 and coverage[-1] > 0.15
    assert all(b >= a - 0.02 for a, b in zip(coverage, coverage[1:]))


def test_hq_black_frame_is_spaces():
    r = get_renderer("hq")
    f = r.render(np.zeros((32, 16, 3), np.uint8))
    assert (f.chars == " ").all()


def test_hq_not_realtime_flag():
    assert get_renderer("hq").realtime is False


@pytest.mark.slow
def test_hq_speed():
    r = get_renderer("hq")
    w, h = r.pixel_size(160, 45)
    img = np.random.default_rng(0).integers(0, 256, (h, w, 3), dtype=np.uint8)
    r.render(img)
    t = time.perf_counter()
    for _ in range(5):
        r.render(img)
    ms = (time.perf_counter() - t) / 5 * 1000
    print(f"hq 160x45: {ms:.1f} ms")
    assert ms < 40
