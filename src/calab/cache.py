"""Pré-processamento: quando um modo não sustenta o FPS do vídeo, renderiza tudo antes e toca do cache."""

from __future__ import annotations

import hashlib
import os
import time
from collections.abc import Callable, Iterator
from pathlib import Path

import numpy as np

from calab.cells import CellFrame, encode
from calab.renderers.base import Renderer
from calab.sources import FileSource, Source

CACHE_VERSION = 2  # mude quando a renderização hq mudar


def cache_dir() -> Path:
    base = os.environ.get("XDG_CACHE_HOME") or str(Path.home() / ".cache")
    return Path(base) / "calab"


def cache_key(path: Path, mode: str, color: bool, cols: int, rows: int, font: Path | None = None) -> str:
    p = Path(path).resolve()
    st = p.stat()
    font_id = ""
    if font is not None:
        f = Path(font).resolve()
        font_id = f"{f}|{f.stat().st_mtime_ns}" if f.exists() else str(f)
    raw = f"{CACHE_VERSION}|{p}|{st.st_mtime_ns}|{st.st_size}|{mode}|{color}|{cols}|{rows}|{font_id}"
    return hashlib.sha1(raw.encode()).hexdigest()[:20]


def measure_fps(source: Source, renderer: Renderer, cols: int, rows: int, n: int = 12) -> float:
    """Quadros por segundo que decodificar + renderizar + codificar consegue sustentar."""
    pw, ph = renderer.pixel_size(cols, rows)
    source.seek(0.0)
    frames = source.frames(pw, ph)
    count, start = 0, None
    for _, rgb in frames:
        encode(renderer.render(rgb))
        if start is None:  # primeiro quadro é aquecimento
            start = time.perf_counter()
            continue
        count += 1
        if count >= n:
            break
    elapsed = time.perf_counter() - start if start is not None else 0.0
    if hasattr(frames, "close"):
        frames.close()
    source.seek(0.0)
    return count / elapsed if elapsed > 0 else float("inf")


class CachedSource:
    """Quadros já renderizados; ``frames`` devolve (t, CellFrame)."""

    prerendered = True
    live = False

    def __init__(self, origin: FileSource, data: dict[str, np.ndarray], mode: str, color: bool):
        self.origin, self.mode, self.color = origin, mode, color
        self.path = origin.path
        self.width, self.height, self.fps = origin.width, origin.height, origin.fps
        self.duration, self.has_audio = origin.duration, origin.has_audio
        self.times = data["times"]
        self.idx = data["idx"]
        self.table = data["table"]
        self.fg = data["fg"] if data["fg"].size else None
        self.bg = data["bg"] if data["bg"].size else None
        self.rows, self.cols = self.idx.shape[1:3]
        self._start = 0.0

    def seek(self, t: float) -> None:
        self._start = max(0.0, t)

    def frames(self, width: int = 0, height: int = 0) -> Iterator[tuple[float, CellFrame]]:
        start, self._start = self._start, 0.0
        i = int(np.searchsorted(self.times, start - 0.5 / self.fps))
        for k in range(i, len(self.times)):
            chars = self.table[self.idx[k]]
            fg = self.fg[k] if self.fg is not None else None
            bg = self.bg[k] if self.bg is not None else None
            yield float(self.times[k]), CellFrame(chars, fg, bg)

    def close(self) -> None:
        self.origin.close()


def _load(path: Path, cols: int, rows: int) -> dict[str, np.ndarray] | None:
    try:
        with np.load(path) as z:
            data = {k: z[k] for k in z.files}
        if data["idx"].shape[1:3] != (rows, cols):
            return None
        return data
    except Exception:  # cache corrompido ou incompleto: refaz
        return None


def prerender(
    source: FileSource,
    renderer: Renderer,
    cols: int,
    rows: int,
    path: Path,
    progress: Callable[[int, int], None],
) -> CachedSource:
    """Renderiza o vídeo inteiro (ou reaproveita o cache em ``path``) e devolve a fonte pré-processada."""
    path = Path(path)
    data = _load(path, cols, rows) if path.exists() else None
    if data is None:
        pw, ph = renderer.pixel_size(cols, rows)
        total = max(1, round((source.duration or 0) * source.fps))
        times, idxs, fgs, bgs = [], [], [], []
        table: dict[str, int] = {}
        source.seek(0.0)
        for i, (t, rgb) in enumerate(source.frames(pw, ph), start=1):
            cf = renderer.render(rgb)
            for ch in np.unique(cf.chars):
                if ch not in table:
                    table[ch] = len(table)
            lookup = np.vectorize(table.__getitem__, otypes=[np.uint16])
            times.append(t)
            idxs.append(lookup(cf.chars))
            if cf.fg is not None:
                fgs.append(cf.fg)
            if cf.bg is not None:
                bgs.append(cf.bg)
            progress(min(i, total - 1), total)
        n = len(times)
        progress(n, n)
        empty = np.zeros((0,), np.uint8)
        data = {
            "times": np.array(times, np.float64),
            "idx": np.stack(idxs) if idxs else np.zeros((0, rows, cols), np.uint16),
            "table": np.array(list(table), dtype="<U1") if table else np.array([" "]),
            "fg": np.stack(fgs) if fgs else empty,
            "bg": np.stack(bgs) if bgs else empty,
        }
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp.npz")
        np.savez_compressed(tmp, **data)
        os.replace(tmp, path)
    else:
        progress(len(data["times"]), len(data["times"]))
    return CachedSource(source, data, renderer.name, renderer.color)
