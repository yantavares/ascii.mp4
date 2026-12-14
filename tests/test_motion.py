import numpy as np

from calab.cells import CellFrame
from calab.motion import MotionEffect


def _cf():
    return CellFrame(np.full((2, 2), "x"), None, None)


def test_first_frame_has_no_motion():
    m = MotionEffect()
    f = m.apply(np.zeros((4, 4, 3), np.uint8), _cf())
    assert f.bg is None or not f.bg.any()


def test_changed_region_highlighted():
    m = MotionEffect()
    a = np.zeros((4, 4, 3), np.uint8)
    b = a.copy()
    b[:2, :2] = 255
    m.apply(a, _cf())
    f = m.apply(b, _cf())
    assert f.bg[0, 0, 0] > 0 and f.bg[1, 1].sum() == 0


def test_reset_forgets_previous_frame():
    m = MotionEffect()
    m.apply(np.zeros((4, 4, 3), np.uint8), _cf())
    m.reset()
    f = m.apply(np.full((4, 4, 3), 255, np.uint8), _cf())
    assert f.bg is None or not f.bg.any()


def test_size_change_does_not_crash():
    m = MotionEffect()
    m.apply(np.zeros((4, 4, 3), np.uint8), _cf())
    f = m.apply(np.zeros((6, 6, 3), np.uint8), CellFrame(np.full((3, 3), "x"), None, None))
    assert f.chars.shape == (3, 3)
