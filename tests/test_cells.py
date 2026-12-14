import numpy as np

from calab.cells import CellFrame, encode


def test_encode_mono():
    f = CellFrame(np.array([["a", "b"]]), None, None)
    assert encode(f) == "\x1b[1;1Hab\x1b[0m"


def test_encode_color_runs_compressed():
    fg = np.array([[[255, 0, 0], [255, 0, 0], [0, 0, 255]]], np.uint8)
    out = encode(CellFrame(np.array([["x", "y", "z"]]), fg, None))
    assert out.count("38;2;255;0;0") == 1
    assert out.count("38;2;0;0;255") == 1


def test_encode_offset():
    f = CellFrame(np.array([["a"], ["b"]]), None, None)
    assert encode(f, left=3, top=2).startswith("\x1b[3;4Ha")


def test_encode_bg_and_shape():
    bg = np.zeros((1, 2, 3), np.uint8)
    f = CellFrame(np.array([["a", "b"]]), None, bg)
    assert (f.rows, f.cols) == (1, 2)
    assert encode(f).count("48;2;0;0;0") == 1
