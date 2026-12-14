"""Modo ``braille``: 2×4 pontos por célula com pontilhado ordenado (alta resolução)."""

from __future__ import annotations

import numpy as np

from calab.cells import CellFrame
from calab.renderers.base import block_mean, luminance, vivid

# bit de cada ponto: _BITS[y, x] para y em 0..3, x em 0..1
_BITS = np.array([[1, 8], [2, 16], [4, 32], [64, 128]], dtype=np.int32)
_BAYER4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32)
_THRESH = (_BAYER4 + 0.5) / 16.0 * 255.0
_GLYPHS = np.array([chr(0x2800 + i) for i in range(256)])


class BrailleRenderer:
    name = "braille"
    realtime = True

    def __init__(self, color: bool = True):
        self.color = color

    def pixel_size(self, cols: int, rows: int) -> tuple[int, int]:
        return cols * 2, rows * 4

    def render(self, rgb: np.ndarray) -> CellFrame:
        h, w = rgb.shape[:2]
        rows, cols = h // 4, w // 2
        lum = luminance(rgb)
        thresh = np.tile(_THRESH, (h // 4 + 1, w // 4 + 1))[:h, :w]
        on = lum > thresh
        cells = on.reshape(rows, 4, cols, 2)
        weights = _BITS[None, :, None, :]
        codes = (cells * weights).sum(axis=(1, 3))
        chars = _GLYPHS[codes]
        fg = None
        if self.color:
            fg = vivid(block_mean(rgb, 4, 2).astype(np.uint8))
        return CellFrame(chars, fg, None)
