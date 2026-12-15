"""Cabeçalho "CALAB" em blocos com degradê 24-bit."""

from __future__ import annotations

_LETTERS = {
    "C": ["▄▀▀▀▀", "█    ", "▀▄▄▄▄"],
    "A": ["▄▀▀▀▄", "█▀▀▀█", "▀   ▀"],
    "L": ["█    ", "█    ", "▀▀▀▀▀"],
    "B": ["█▀▀▀▄", "█▀▀▀▄", "▀▀▀▀ "],
}
_WORD = "CALAB"
_FROM, _TO = (255, 95, 210), (90, 200, 255)
TAGLINE = "vídeo em texto, direto no terminal"


def _gradient(text: str, offset: int = 0, span: int | None = None) -> str:
    span = span or max(1, len(text))
    out = []
    for i, ch in enumerate(text):
        k = min(1.0, (i + offset) / max(1, span - 1))
        r, g, b = (round(a + (c - a) * k) for a, c in zip(_FROM, _TO))
        out.append(f"\x1b[38;2;{r};{g};{b}m{ch}" if ch != " " else ch)
    return "".join(out) + "\x1b[0m"


def _bitmap() -> list[list[bool]]:
    """Logo como bitmap: cada linha de meio-blocos vira 2 linhas de pixels."""
    rows = ["  ".join(_LETTERS[c][row] for c in _WORD) for row in range(3)]
    top = {"▀": True, "█": True}
    bottom = {"▄": True, "█": True}
    bits = []
    for row in rows:
        bits.append([top.get(ch, False) for ch in row])
        bits.append([bottom.get(ch, False) for ch in row])
    return bits


def _encode(bits: list[list[bool]]) -> list[str]:
    glyph = {(True, True): "█", (True, False): "▀", (False, True): "▄", (False, False): " "}
    return ["".join(glyph[(a, b)] for a, b in zip(bits[y], bits[y + 1])).rstrip() for y in range(0, len(bits), 2)]


def scale_for(cols: int, rows: int | None) -> int:
    """Maior ampliação inteira que ocupa ~60% da largura e ~30% da altura do terminal."""
    width = len(_bitmap()[0])
    s = max(1, int(cols * 0.6) // width)
    if rows is not None:
        s = min(s, max(1, int(rows * 0.3) // 3))
    return s


def lines(cols: int, rows: int | None = None) -> list[str]:
    """Linhas do logo (com cor) que cabem em ``cols`` colunas, ampliado conforme o terminal."""
    bits = _bitmap()
    width = len(bits[0])
    if cols < width:
        return [_gradient("calab"[:cols])]
    s = scale_for(cols, rows)
    big = [[b for b in row for _ in range(s)] for row in bits for _ in range(s)]
    art = _encode(big)
    width *= s
    out = [_gradient(row, span=width) for row in art]
    if cols >= len(TAGLINE):
        out.append("\x1b[38;2;150;160;175m" + TAGLINE.center(width)[:cols].rstrip() + "\x1b[0m")
    return out


def render(cols: int, rows: int | None = None) -> str:
    return "\n".join(lines(cols, rows))
