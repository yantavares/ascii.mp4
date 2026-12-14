"""Modo ``blocks``: meio-bloco ▀ com cor de frente (pixel de cima) e fundo (pixel de baixo)."""

from __future__ import annotations

import numpy as np

from calab.cells import CellFrame
from calab.renderers.base import to_gray_rgb


class BlocksRenderer:
    name = "blocks"
    realtime = True

    def __init__(self, color: bool = True):
        self.color = color

    def pixel_size(self, cols: int, rows: int) -> tuple[int, int]:
        return cols, rows * 2

    def render(self, rgb: np.ndarray) -> CellFrame:
        if not self.color:
            rgb = to_gray_rgb(rgb)
        top = np.ascontiguousarray(rgb[0::2])
        bottom = np.ascontiguousarray(rgb[1::2])
        chars = np.full(top.shape[:2], "▀")
        return CellFrame(chars, top, bottom)
