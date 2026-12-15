"""Exportação: renderiza o vídeo no modo escolhido e grava um MP4 (H.264 + AAC) com o áudio original."""

from __future__ import annotations

from collections.abc import Callable
from fractions import Fraction
import os
from pathlib import Path

import av
import numpy as np

from calab.audio import CHANNELS, SAMPLE_RATE, load_audio
from calab.cells import CellFrame
from calab.errors import CalabError
from calab.geometry import fit
from calab.motion import MotionEffect
from calab.renderers import get_renderer
from calab.renderers.glyph import CELL_H, CELL_W, GlyphAtlas, load_atlas
from calab.sources import FileSource

BACKGROUND = (12, 14, 18)
MONO_INK = (220, 220, 220)
AUDIO_CHUNK = 1024
OUTPUT_EXTS = {".mp4", ".mov", ".mkv"}
VIDEO_TIME_BASE = Fraction(1, 1000)  # ms: preserva o tempo real de cada quadro (vídeos de taxa variável)


def _check_output(path: Path, out: Path) -> None:
    if out.resolve() == Path(path).resolve():
        raise CalabError("A saída é o mesmo arquivo do vídeo de entrada: escolha outro nome com -o")
    if not out.parent.is_dir():
        raise CalabError(f"Pasta de saída não existe: {out.parent}")
    if out.suffix.lower() not in OUTPUT_EXTS:
        raise CalabError("Use uma extensão .mp4, .mov ou .mkv para o arquivo de saída")


class _MaskTable:
    """Máscaras de tinta (cell_h×cell_w) para os glifos da fonte, ▀ e os 256 padrões braille."""

    def __init__(self, atlas: GlyphAtlas):
        ch, cw = atlas.cell_h, atlas.cell_w
        masks = [np.zeros((ch, cw), np.float32)]  # índice 0: vazio
        self.index: dict[str, int] = {}
        for c, bmp in zip(atlas.chars, atlas.bitmaps):
            self.index[c] = len(masks)
            masks.append(bmp)
        half = np.zeros((ch, cw), np.float32)
        half[: ch // 2] = 1.0
        self.index["▀"] = len(masks)
        masks.append(half)
        dot_bits = [(0, 0, 1), (0, 1, 2), (0, 2, 4), (1, 0, 8), (1, 1, 16), (1, 2, 32), (0, 3, 64), (1, 3, 128)]
        dw, dh = cw // 2, ch // 4
        sw, sh = max(1, dw // 2), max(1, dh // 2)
        for code in range(256):
            m = np.zeros((ch, cw), np.float32)
            for x, y, bit in dot_bits:
                if code & bit:
                    x0, y0 = x * dw + (dw - sw) // 2, y * dh + (dh - sh) // 2
                    m[y0 : y0 + sh, x0 : x0 + sw] = 1.0
            self.index[chr(0x2800 + code)] = len(masks)
            masks.append(m)
        self.masks = np.stack(masks)

    def lookup(self, chars: np.ndarray) -> np.ndarray:
        uniq, inverse = np.unique(chars, return_inverse=True)
        ids = np.array([self.index.get(c, 0) for c in uniq], np.intp)
        return self.masks[ids[inverse.reshape(chars.shape)]]


_TABLES: dict[int, _MaskTable] = {}


def rasterize(frame: CellFrame, atlas: GlyphAtlas, background: tuple[int, int, int] = BACKGROUND) -> np.ndarray:
    """Desenha as células como imagem RGB (rows·cell_h × cols·cell_w)."""
    table = _TABLES.setdefault(id(atlas), _MaskTable(atlas))
    rows, cols = frame.chars.shape
    ch, cw = atlas.cell_h, atlas.cell_w
    mask = table.lookup(frame.chars)  # (rows, cols, ch, cw)
    if frame.bg is not None:
        bg = frame.bg.astype(np.float32)
    else:
        bg = np.broadcast_to(np.array(background, np.float32), (rows, cols, 3))
    if frame.fg is not None:
        fg = frame.fg.astype(np.float32)
    else:
        fg = np.broadcast_to(np.array(MONO_INK, np.float32), (rows, cols, 3))
    m = mask[..., None]  # (rows, cols, ch, cw, 1)
    cells = bg[:, :, None, None, :] * (1.0 - m) + fg[:, :, None, None, :] * m
    img = cells.transpose(0, 2, 1, 3, 4).reshape(rows * ch, cols * cw, 3)
    return np.clip(img + 0.5, 0, 255).astype(np.uint8)


def export(
    path: Path,
    out: Path,
    mode: str,
    color: bool,
    motion: bool,
    cols: int = 160,
    progress: Callable[[int, int], None] | None = None,
    font: Path | None = None,
) -> Path:
    out = Path(out)
    _check_output(path, out)
    source = FileSource(path)
    tmp = out.with_name(f".{out.stem}.calab-tmp{out.suffix}")
    try:
        n = _encode(source, path, tmp, mode, color, motion, cols, progress, font)
        os.replace(tmp, out)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
    finally:
        source.close()
    if progress:
        progress(n, n)
    return out


def _encode(source, path, out, mode, color, motion, cols, progress, font) -> int:
    renderer = get_renderer(mode, color, font)
    atlas = load_atlas(font)
    effect = MotionEffect() if motion else None
    cols, rows = fit(source.width, source.height, cols, 10**6, CELL_W / CELL_H)
    rows += rows % 2  # H.264 4:2:0 exige dimensões pares (largura já é múltipla de 8)
    width, height = cols * CELL_W, rows * CELL_H
    total = max(1, round((source.duration or 0) * source.fps))
    rate = Fraction(source.fps).limit_denominator(1001)
    pcm = load_audio(path)

    with av.open(str(out), "w") as container:
        vstream = container.add_stream("libx264", rate=rate, options={"crf": "18", "preset": "veryfast"})
        vctx = vstream.codec_context
        vctx.width, vctx.height, vctx.pix_fmt = width, height, "yuv420p"
        vctx.time_base = VIDEO_TIME_BASE
        vstream.time_base = VIDEO_TIME_BASE
        astream = None
        if pcm is not None:
            astream = container.add_stream("aac", rate=SAMPLE_RATE)
            astream.codec_context.layout = "stereo"
        audio_pos = 0

        def push_audio(until_seconds: float | None) -> None:
            nonlocal audio_pos
            if astream is None:
                return
            end = len(pcm) if until_seconds is None else min(len(pcm), int(until_seconds * SAMPLE_RATE))
            while audio_pos + AUDIO_CHUNK <= end or (until_seconds is None and audio_pos < end):
                chunk = pcm[audio_pos : audio_pos + AUDIO_CHUNK]
                frame = av.AudioFrame.from_ndarray(chunk.reshape(1, -1), format="s16", layout="stereo")
                frame.sample_rate = SAMPLE_RATE
                frame.pts = audio_pos
                frame.time_base = Fraction(1, SAMPLE_RATE)
                for packet in astream.encode(frame):
                    container.mux(packet)
                audio_pos += len(chunk)

        n, last_pts = 0, -1
        pw, ph = renderer.pixel_size(cols, rows)
        for t, rgb in source.frames(pw, ph):
            cells = renderer.render(rgb)
            if effect is not None:
                cells = effect.apply(rgb, cells)
            frame = av.VideoFrame.from_ndarray(rasterize(cells, atlas), format="rgb24")
            last_pts = max(last_pts + 1, round(t / VIDEO_TIME_BASE))
            frame.pts = last_pts
            frame.time_base = VIDEO_TIME_BASE
            for packet in vstream.encode(frame):
                container.mux(packet)
            n += 1
            push_audio(t)
            if progress:
                progress(min(n, total - 1), total)
        for packet in vstream.encode():
            container.mux(packet)
        push_audio(None)
        if astream is not None:
            for packet in astream.encode():
                container.mux(packet)
    return n
