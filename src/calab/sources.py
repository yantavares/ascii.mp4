"""Fontes de quadros: arquivos de vídeo (PyAV) e webcams (OpenCV)."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Protocol

import av
import numpy as np

from calab.errors import CalabError


class Source(Protocol):
    width: int
    height: int
    fps: float
    duration: float | None
    has_audio: bool

    def frames(self, width: int, height: int) -> Iterator[tuple[float, np.ndarray]]:
        """Quadros (tempo em s, RGB height×width×3 uint8) a partir da posição atual."""
        ...

    def seek(self, t: float) -> None: ...

    def close(self) -> None: ...


class FileSource:
    """Arquivo de vídeo decodificado pelo FFmpeg embutido no PyAV."""

    def __init__(self, path: Path):
        self.path = Path(path)
        if not self.path.is_file():
            raise CalabError(f"Arquivo não encontrado: {self.path}")
        try:
            self._container = av.open(str(self.path))
        except (av.error.FFmpegError, ValueError, OSError):
            raise CalabError(f"Não consegui abrir {self.path.name} como vídeo") from None
        if not self._container.streams.video:
            self._container.close()
            raise CalabError(f"Não consegui abrir {self.path.name} como vídeo")
        self._stream = self._container.streams.video[0]
        self._stream.codec_context.thread_type = "AUTO"
        ctx = self._stream.codec_context
        self.width, self.height = ctx.width, ctx.height
        rate = self._stream.average_rate or self._stream.guessed_rate
        self.fps = float(rate) if rate else 25.0
        if self._container.duration:
            self.duration: float | None = self._container.duration / av.time_base
        elif self._stream.duration and self._stream.time_base:
            self.duration = float(self._stream.duration * self._stream.time_base)
        else:
            self.duration = None
        self.has_audio = bool(self._container.streams.audio)
        self._start = 0.0

    def seek(self, t: float) -> None:
        self._start = max(0.0, t)

    def frames(self, width: int, height: int) -> Iterator[tuple[float, np.ndarray]]:
        start, self._start = self._start, 0.0
        stream = self._stream
        if start > 0:
            self._container.seek(int(start / stream.time_base), stream=stream, backward=True)
        else:
            self._container.seek(0)
        try:
            for frame in self._container.decode(stream):
                t = frame.time if frame.time is not None else 0.0
                if t < start - 0.5 / self.fps:
                    continue
                rgb = frame.to_ndarray(width=width, height=height, format="rgb24", interpolation="AREA")
                yield t, rgb
        except av.error.FFmpegError:
            return

    def close(self) -> None:
        self._container.close()
