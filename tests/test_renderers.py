import numpy as np
import pytest

from calab.renderers import REALTIME_MODES, get_renderer


def test_pixel_sizes():
    assert get_renderer("ascii").pixel_size(10, 5) == (10, 5)
    assert get_renderer("color").pixel_size(10, 5) == (10, 5)
    assert get_renderer("blocks").pixel_size(10, 5) == (10, 10)
    assert get_renderer("braille").pixel_size(10, 5) == (20, 20)


def test_ascii_black_is_space_white_is_densest():
    r = get_renderer("ascii")
    img = np.zeros((1, 2, 3), np.uint8)
    img[0, 1] = 255
    f = r.render(img)
    assert f.chars[0, 0] == " " and f.chars[0, 1] != " " and f.fg is None


def test_color_mode_keeps_pixel_color():
    img = np.zeros((1, 1, 3), np.uint8)
    img[0, 0] = (200, 10, 10)
    f = get_renderer("color").render(img)
    assert f.fg is not None and f.fg[0, 0, 0] > f.fg[0, 0, 1]


def test_blocks_top_bottom_colors():
    img = np.zeros((2, 1, 3), np.uint8)
    img[0, 0] = (255, 0, 0)
    img[1, 0] = (0, 0, 255)
    f = get_renderer("blocks").render(img)
    assert f.chars[0, 0] == "▀"
    assert tuple(f.fg[0, 0]) == (255, 0, 0) and tuple(f.bg[0, 0]) == (0, 0, 255)


def test_blocks_mono_is_gray():
    img = np.zeros((2, 1, 3), np.uint8)
    img[0, 0] = (255, 0, 0)
    f = get_renderer("blocks", color=False).render(img)
    r, g, b = f.fg[0, 0]
    assert r == g == b


def test_braille_full_and_empty():
    r = get_renderer("braille", color=False)
    assert r.render(np.zeros((4, 2, 3), np.uint8)).chars[0, 0] == "⠀"
    img = np.zeros((4, 2, 3), np.uint8)
    img[:, 0] = 255  # coluna esquerda acesa
    assert r.render(img).chars[0, 0] == chr(0x2800 + 1 + 2 + 4 + 64)


def test_unknown_mode():
    with pytest.raises(ValueError):
        get_renderer("nope")


def test_realtime_modes_flagged():
    for m in REALTIME_MODES:
        assert get_renderer(m).realtime
