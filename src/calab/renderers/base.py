"""Interface comum dos renderizadores e utilidades de imagem."""

from __future__ import annotations

from typing import Protocol

import numpy as np

from calab.cells import CellFrame


class Renderer(Protocol):
    name: str
    realtime: bool
    color: bool

    def pixel_size(self, cols: int, rows: int) -> tuple[int, int]:
        """(largura, altura) em pixels que a fonte deve entregar para uma grade cols×rows."""
        ...

    def render(self, rgb: np.ndarray) -> CellFrame:
        """Converte um quadro RGB (do tamanho de ``pixel_size``) em células."""
        ...


def luminance(rgb: np.ndarray) -> np.ndarray:
    """Luminância 0–255 (float32) de um quadro RGB."""
    f = rgb.astype(np.float32)
    return 0.299 * f[..., 0] + 0.587 * f[..., 1] + 0.114 * f[..., 2]


def to_gray_rgb(rgb: np.ndarray) -> np.ndarray:
    lum = luminance(rgb).clip(0, 255).astype(np.uint8)
    return np.repeat(lum[..., None], 3, axis=-1)


def vivid(colors: np.ndarray, floor: int = 160) -> np.ndarray:
    """Clareia cores escuras (sem mudar o matiz) para que o texto fique legível no fundo preto."""
    c = colors.astype(np.float32)
    peak = c.max(axis=-1, keepdims=True)
    scale = np.where(peak > 0, np.maximum(1.0, floor / np.maximum(peak, 1)), 1.0)
    return (c * scale).clip(0, 255).astype(np.uint8)


def block_mean(img: np.ndarray, bh: int, bw: int) -> np.ndarray:
    """Média por blocos bh×bw (as dimensões da imagem são múltiplas do bloco)."""
    h, w = img.shape[:2]
    rest = img.shape[2:]
    v = img.reshape(h // bh, bh, w // bw, bw, *rest).astype(np.float32)
    return v.mean(axis=(1, 3))
