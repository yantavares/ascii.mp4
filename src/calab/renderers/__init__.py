"""Registro dos modos de renderização."""

from __future__ import annotations

from pathlib import Path

from calab.renderers.base import Renderer

MODES = ("ascii", "color", "blocks", "braille", "hq")
DEFAULT_MODE = "ascii"
REALTIME_MODES = ("ascii", "color", "blocks", "braille")

MODE_LABELS = {
    "ascii": "ASCII clássico, sem cor",
    "color": "ASCII colorido",
    "blocks": "meio-blocos coloridos (mais fiel)",
    "braille": "braille, alta resolução",
    "hq": "glifos da fonte, alta qualidade",
}


def get_renderer(mode: str, color: bool = True, font: Path | None = None) -> Renderer:
    if mode == "ascii":
        from calab.renderers.ramp import RampRenderer

        return RampRenderer(color=False)
    if mode == "color":
        from calab.renderers.ramp import RampRenderer

        return RampRenderer(color=color)
    if mode == "blocks":
        from calab.renderers.blocks import BlocksRenderer

        return BlocksRenderer(color)
    if mode == "braille":
        from calab.renderers.braille import BrailleRenderer

        return BrailleRenderer(color)
    if mode == "hq":
        from calab.renderers.glyph import GlyphRenderer

        return GlyphRenderer(color, font)
    raise ValueError(f"modo desconhecido: {mode}")


__all__ = ["DEFAULT_MODE", "MODES", "REALTIME_MODES", "MODE_LABELS", "Renderer", "get_renderer"]
