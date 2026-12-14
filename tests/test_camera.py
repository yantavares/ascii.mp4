import cv2
import numpy as np
import pytest

from calab.errors import CalabError
from calab.sources import CameraSource, list_cameras


def left_red_bgr(w, h):
    img = np.zeros((h, w, 3), np.uint8)
    img[:, : w // 2] = (0, 0, 255)  # BGR: vermelho na metade esquerda
    return img


def fake_capture(working, frame=None):
    frame = frame if frame is not None else np.zeros((20, 40, 3), np.uint8)

    class FakeCapture:
        def __init__(self, index, *args):
            self.index = index
            self.ok = index in working

        def isOpened(self):
            return self.ok

        def read(self):
            return (True, frame.copy()) if self.ok else (False, None)

        def get(self, prop):
            return {cv2.CAP_PROP_FRAME_WIDTH: frame.shape[1], cv2.CAP_PROP_FRAME_HEIGHT: frame.shape[0],
                    cv2.CAP_PROP_FPS: 30}.get(prop, 0)

        def set(self, *a):
            return True

        def release(self):
            pass

    return FakeCapture


def test_list_cameras_skips_unopenable(monkeypatch):
    monkeypatch.setattr(cv2, "VideoCapture", fake_capture(working={0, 2}))
    cams = list_cameras(4)
    assert [c.index for c in cams] == [0, 2]
    assert (cams[0].width, cams[0].height) == (40, 20) and cams[0].name


def test_camera_mirror_and_resize(monkeypatch):
    monkeypatch.setattr(cv2, "VideoCapture", fake_capture(working={0}, frame=left_red_bgr(40, 20)))
    src = CameraSource(0, mirror=True)
    _, rgb = next(src.frames(8, 4))
    assert rgb.shape == (4, 8, 3) and rgb[0, -1, 0] == 255 and rgb[0, 0, 0] == 0
    assert src.duration is None and not src.has_audio


def test_camera_no_mirror(monkeypatch):
    monkeypatch.setattr(cv2, "VideoCapture", fake_capture(working={0}, frame=left_red_bgr(40, 20)))
    _, rgb = next(CameraSource(0, mirror=False).frames(8, 4))
    assert rgb[0, 0, 0] == 255


def test_camera_unavailable(monkeypatch):
    monkeypatch.setattr(cv2, "VideoCapture", fake_capture(working=set()))
    with pytest.raises(CalabError, match="câmera 3"):
        CameraSource(3)
