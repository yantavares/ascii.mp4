"""Modo ``hq``: cada célula vira o glifo da fonte cujo desenho mais se parece com ela.

Evolução do motor C++ original (comparação pixel a pixel com os caracteres da fonte),
feita para o quadro inteiro de uma vez, num único produto matricial. Corrige o bug do
original, que invertia o bloco a cada comparação.

A pontuação de cada glifo ``g`` para uma célula ``x`` combina forma e brilho:

    SHAPE_PENALTY·‖g̃‖² − 2·x̃·g̃  +  BRIGHTNESS_WEIGHT·D·(k·x̄ − ḡ)²

onde ``x̃``/``g̃`` são os desenhos sem a média (forma), ``x̄``/``ḡ`` as médias (brilho),
``D`` o número de pixels e ``k`` a cobertura do glifo mais denso (branco total = glifo
mais "cheio"). Só a distância L2 pura escolhe sempre os mesmos poucos glifos.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from calab import assets_path
from calab.cells import CellFrame
from calab.renderers.base import block_mean, luminance, vivid

CELL_W, CELL_H = 8, 16
SHAPE_PENALTY = 0.2
BRIGHTNESS_WEIGHT = 12.0
CHARSET = "".join(chr(c) for c in range(32, 127))


class GlyphAtlas:
    """Bitmaps (tinta = 1) de cada caractere, no tamanho exato de uma célula."""

    def __init__(self, font_path: Path, cell_w: int, cell_h: int, chars: str = CHARSET):
        self.cell_w, self.cell_h, self.chars = cell_w, cell_h, chars
        font, (bx0, by0, bx1, by1) = self._fit_font(Path(font_path), cell_w, cell_h, chars)
        x0 = (cell_w - (bx1 - bx0)) / 2 - bx0
        y0 = (cell_h - (by1 - by0)) / 2 - by0
        bitmaps = np.zeros((len(chars), cell_h, cell_w), np.float32)
        for i, ch in enumerate(chars):
            img = Image.new("L", (cell_w, cell_h), 0)
            ImageDraw.Draw(img).text((x0, y0), ch, font=font, fill=255, anchor="la")
            bitmaps[i] = np.asarray(img, np.float32) / 255.0
        self.bitmaps = bitmaps
        self.index = {c: i for i, c in enumerate(chars)}

    @staticmethod
    def _ink_box(font: ImageFont.FreeTypeFont, chars: str) -> tuple[int, int, int, int]:
        """Caixa que contém a tinta de todos os caracteres (âncora no topo da linha)."""
        boxes = [font.getbbox(c, anchor="la") for c in chars if c.strip()]
        return (
            min(b[0] for b in boxes),
            min(b[1] for b in boxes),
            max(b[2] for b in boxes),
            max(b[3] for b in boxes),
        )

    @classmethod
    def _fit_font(cls, path: Path, cell_w: int, cell_h: int, chars: str):
        """Maior tamanho de fonte cuja tinta (de todos os caracteres) cabe na célula."""
        best = None
        for size in range(4, cell_h * 3):
            font = ImageFont.truetype(str(path), size)
            box = cls._ink_box(font, chars)
            if box[2] - box[0] <= cell_w and box[3] - box[1] <= cell_h:
                best = (font, box)
            elif best is not None:
                break
        if best is None:
            font = ImageFont.truetype(str(path), 4)
            best = (font, cls._ink_box(font, chars))
        return best


_ATLAS_CACHE: dict[tuple[str, int, int], GlyphAtlas] = {}


def load_atlas(font: Path | None = None, cell_w: int = CELL_W, cell_h: int = CELL_H) -> GlyphAtlas:
    path = Path(font) if font else assets_path("ComicMono.ttf")
    key = (str(path), cell_w, cell_h)
    if key not in _ATLAS_CACHE:
        _ATLAS_CACHE[key] = GlyphAtlas(path, cell_w, cell_h)
    return _ATLAS_CACHE[key]


class GlyphRenderer:
    name = "hq"
    realtime = False

    def __init__(self, color: bool = True, font: Path | None = None):
        self.color = color
        self.atlas = load_atlas(font)
        g = self.atlas.bitmaps.reshape(len(self.atlas.chars), -1)
        self._dim = g.shape[1]
        self._gmean = g.mean(axis=1)  # (N,)
        self._k = float(self._gmean.max())
        centered = g - self._gmean[:, None]
        self._gt = np.ascontiguousarray(centered.T)  # (D, N)
        self._g2 = (centered * centered).sum(axis=1)  # (N,)
        self._chars = np.array(list(self.atlas.chars))

    def pixel_size(self, cols: int, rows: int) -> tuple[int, int]:
        return cols * CELL_W, rows * CELL_H

    def render(self, rgb: np.ndarray) -> CellFrame:
        h, w = rgb.shape[:2]
        rows, cols = h // CELL_H, w // CELL_W
        rgb = rgb[: rows * CELL_H, : cols * CELL_W]
        lum = luminance(rgb) / 255.0
        lo, hi = np.percentile(lum[::3, ::3], (2, 98)) if lum.size else (0.0, 1.0)
        if hi - lo > 0.05:
            lum = np.clip((lum - lo) / (hi - lo), 0.0, 1.0)
        x = (
            lum.reshape(rows, CELL_H, cols, CELL_W)
            .transpose(0, 2, 1, 3)
            .reshape(rows * cols, CELL_H * CELL_W)
            .astype(np.float32)
        )
        xmean = x.mean(axis=1)
        x -= xmean[:, None]
        brightness = (self._k * xmean[:, None] - self._gmean[None, :]) ** 2
        scores = SHAPE_PENALTY * self._g2[None, :] - 2.0 * (x @ self._gt) + BRIGHTNESS_WEIGHT * self._dim * brightness
        idx = scores.argmin(axis=1).reshape(rows, cols)
        chars = self._chars[idx]
        fg = vivid(block_mean(np.ascontiguousarray(rgb), CELL_H, CELL_W)) if self.color else None
        return CellFrame(chars, fg, None)
