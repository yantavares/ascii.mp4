"""Modos ``ascii`` (monocromático) e ``color`` (rampa de brilho com cor 24-bit)."""

from __future__ import annotations

import numpy as np

from calab.cells import CellFrame
from calab.renderers.base import luminance, vivid

# do mais escuro (espaço) ao mais claro, pensado para fundo escuro
RAMP = " .'`,:;-~=+*!ic?7oaJ0OX%#&@"
_RAMP_ARR = np.array(list(RAMP))


class RampRenderer:
    realtime = True

    def __init__(self, color: bool):
        self.color = color
        self.name = "color" if color else "ascii"

    def pixel_size(self, cols: int, rows: int) -> tuple[int, int]:
        return cols, rows

    def render(self, rgb: np.ndarray) -> CellFrame:
        lum = luminance(rgb) / 255.0
        idx = np.rint(lum ** 0.9 * (len(RAMP) - 1)).astype(np.intp)
        chars = _RAMP_ARR[idx]
        fg = vivid(rgb) if self.color else None
        return CellFrame(chars, fg, None)
