"""Efeito ``--motion``: pinta de vermelho o fundo das células onde a imagem mudou."""

from __future__ import annotations

from dataclasses import replace

import cv2
import numpy as np

from calab.cells import CellFrame
from calab.renderers.base import luminance


class MotionEffect:
    def __init__(self, threshold: int = 25):
        self.threshold = threshold
        self._prev: np.ndarray | None = None

    def reset(self) -> None:
        self._prev = None

    def apply(self, rgb: np.ndarray, frame: CellFrame) -> CellFrame:
        rows, cols = frame.chars.shape
        lum = cv2.blur(luminance(rgb), (3, 3))
        small = cv2.resize(lum, (cols, rows), interpolation=cv2.INTER_AREA)
        prev, self._prev = self._prev, small
        if prev is None or prev.shape != small.shape:
            return frame
        diff = np.abs(small - prev)
        moving = diff > self.threshold
        if not moving.any() and frame.bg is None:
            return frame
        bg = frame.bg.copy() if frame.bg is not None else np.zeros((rows, cols, 3), np.uint8)
        red = np.minimum(255, diff * 3).astype(np.uint8)
        bg[moving] = 0
        bg[moving, 0] = red[moving]
        return replace(frame, bg=bg)
