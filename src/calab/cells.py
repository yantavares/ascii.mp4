"""Grade de células (caractere + cores) e sua codificação em sequências ANSI."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

RESET = "\x1b[0m"


@dataclass
class CellFrame:
    chars: np.ndarray  # (H, W) dtype <U1
    fg: np.ndarray | None = None  # (H, W, 3) uint8
    bg: np.ndarray | None = None  # (H, W, 3) uint8

    @property
    def rows(self) -> int:
        return self.chars.shape[0]

    @property
    def cols(self) -> int:
        return self.chars.shape[1]


def _color_codes(colors: np.ndarray, base: int) -> tuple[np.ndarray, np.ndarray]:
    """Para cada célula: se a cor muda em relação à anterior na linha, e o código ANSI."""
    packed = (
        colors[..., 0].astype(np.uint32) << 16
        | colors[..., 1].astype(np.uint32) << 8
        | colors[..., 2].astype(np.uint32)
    )
    changed = np.ones(packed.shape, dtype=bool)
    changed[:, 1:] = packed[:, 1:] != packed[:, :-1]
    return changed, packed


def _sgr(packed: int, base: int) -> str:
    return f"\x1b[{base};2;{packed >> 16};{(packed >> 8) & 255};{packed & 255}m"


def encode(frame: CellFrame, left: int = 0, top: int = 0) -> str:
    """Codifica o quadro, posicionando cada linha e emitindo cor só quando ela muda."""
    rows, cols = frame.chars.shape
    fg_changed = bg_changed = None
    if frame.fg is not None:
        fg_changed, fg_packed = _color_codes(frame.fg, 38)
    if frame.bg is not None:
        bg_changed, bg_packed = _color_codes(frame.bg, 48)

    out: list[str] = []
    for y in range(rows):
        out.append(f"\x1b[{top + y + 1};{left + 1}H")
        chars = frame.chars[y]
        if fg_changed is None and bg_changed is None:
            out.append("".join(chars.tolist()))
        else:
            fgc = fg_changed[y].tolist() if fg_changed is not None else None
            fgp = fg_packed[y].tolist() if fg_changed is not None else None
            bgc = bg_changed[y].tolist() if bg_changed is not None else None
            bgp = bg_packed[y].tolist() if bg_changed is not None else None
            parts = []
            for x, ch in enumerate(chars.tolist()):
                if fgc is not None and fgc[x]:
                    parts.append(_sgr(fgp[x], 38))
                if bgc is not None and bgc[x]:
                    parts.append(_sgr(bgp[x], 48))
                parts.append(ch)
            out.append("".join(parts))
        out.append(RESET)
    return "".join(out)
