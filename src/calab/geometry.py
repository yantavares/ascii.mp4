"""Tamanho do terminal, proporção da célula e encaixe do vídeo na grade."""

from __future__ import annotations

import fcntl
import os
import shutil
import struct
import termios

MIN_COLS, MIN_ROWS = 20, 6
DEFAULT_ASPECT = 0.5  # largura / altura de uma célula típica


def _winsize(fd: int = 1) -> tuple[int, int, int, int] | None:
    try:
        data = fcntl.ioctl(fd, termios.TIOCGWINSZ, b"\0" * 8)
        rows, cols, xpix, ypix = struct.unpack("HHHH", data)
        return rows, cols, xpix, ypix
    except OSError:
        return None


def terminal_size() -> tuple[int, int]:
    """(colunas, linhas) do terminal; 80×24 se não for possível descobrir."""
    size = shutil.get_terminal_size(fallback=(80, 24))
    return size.columns, size.lines


def cell_aspect() -> float:
    """Proporção largura/altura da célula: CALAB_CELL_ASPECT, senão os pixels do terminal, senão 0.5."""
    env = os.environ.get("CALAB_CELL_ASPECT")
    if env:
        try:
            return float(env)
        except ValueError:
            pass
    for fd in (1, 0, 2):
        ws = _winsize(fd)
        if ws:
            rows, cols, xpix, ypix = ws
            if rows and cols and xpix and ypix:
                aspect = (xpix / cols) / (ypix / rows)
                if 0.2 <= aspect <= 1.5:
                    return aspect
            break
    return DEFAULT_ASPECT


def fit(src_w: int, src_h: int, max_cols: int, max_rows: int, aspect: float) -> tuple[int, int]:
    """Maior grade (cols, rows) que cabe em max_cols×max_rows mantendo a proporção do vídeo."""
    cols = max(1, max_cols)
    rows = round(cols * aspect * src_h / src_w)
    if rows > max_rows:
        rows = max_rows
        cols = int(max_rows * src_w / (src_h * aspect))
    return max(1, min(cols, max_cols)), max(1, rows)
