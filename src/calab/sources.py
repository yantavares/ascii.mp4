"""Fontes de quadros: arquivos de vídeo (PyAV) e webcams (OpenCV)."""

from __future__ import annotations

import sys
import time
from collections.abc import Iterator
from dataclasses import dataclass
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
    live: bool  # True para webcam: sem tempos próprios, mostra sempre o quadro mais recente

    def frames(self, width: int, height: int) -> Iterator[tuple[float, np.ndarray]]:
        """Quadros (tempo em s, RGB height×width×3 uint8) a partir da posição atual."""
        ...

    def seek(self, t: float) -> None: ...

    def close(self) -> None: ...


def video_start(stream) -> float:
    """Instante (s) do primeiro quadro do stream de vídeo; 0 se desconhecido."""
    if stream.start_time is not None and stream.time_base:
        return float(stream.start_time * stream.time_base)
    return 0.0


class FileSource:
    """Arquivo de vídeo decodificado pelo FFmpeg embutido no PyAV."""

    live = False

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
        # alguns formatos (.ts/.m2ts/.mts) não começam em 0: os tempos passam a contar do 1º quadro
        self.origin = video_start(self._stream)
        # vídeos de celular guardam a rotação como metadado: aplicamos como o ffmpeg faz
        self._turns = self._probe_turns()
        if self._turns % 2:
            self.width, self.height = self.height, self.width

    def _probe_turns(self) -> int:
        """Quartos de volta (anti-horário) a aplicar em cada quadro, lidos do primeiro quadro."""
        try:
            frame = next(self._container.decode(self._stream))
            rotation = getattr(frame, "rotation", 0) or 0
        except (StopIteration, av.error.FFmpegError):
            rotation = 0
        try:
            self._container.seek(0)
        except av.error.FFmpegError:
            pass
        return round(rotation / 90) % 4

    def seek(self, t: float) -> None:
        self._start = max(0.0, t)

    def _rewind(self, start: float) -> None:
        stream = self._stream
        try:
            if start > 0:
                target = int((start + self.origin) / stream.time_base)
                self._container.seek(target, stream=stream, backward=True)
            else:
                self._container.seek(0)
        except av.error.FFmpegError:
            pass  # fonte sem busca (ex.: .h264 cru): segue do ponto atual

    def frames(self, width: int, height: int) -> Iterator[tuple[float, np.ndarray]]:
        start, self._start = self._start, 0.0
        yielded = False
        for item in self._frames_from(start, width, height):
            yielded = True
            yield item
        if not yielded and start > 0:
            # a busca do contêiner falhou (comum em .ts): volta ao início e avança decodificando
            self._start = 0.0
            self._seekable_container()  # volta ao início, se der
            for item in self._frames_from(start, width, height, rewind=False):
                yield item

    def _seekable_container(self) -> bool:
        try:
            self._container.seek(0)
            return True
        except av.error.FFmpegError:
            return False

    def _frames_from(
        self, start: float, width: int, height: int, rewind: bool = True
    ) -> Iterator[tuple[float, np.ndarray]]:
        stream = self._stream
        if rewind:
            self._rewind(start)
        try:
            for frame in self._container.decode(stream):
                t = (frame.time if frame.time is not None else self.origin) - self.origin
                if t < start - 0.5 / self.fps:
                    continue
                if self._turns % 2:
                    rgb = frame.to_ndarray(width=height, height=width, format="rgb24", interpolation="AREA")
                else:
                    rgb = frame.to_ndarray(width=width, height=height, format="rgb24", interpolation="AREA")
                if self._turns:
                    rgb = np.ascontiguousarray(np.rot90(rgb, self._turns))
                yield t, rgb
        except av.error.FFmpegError:
            return

    def close(self) -> None:
        self._container.close()


@dataclass
class CameraInfo:
    index: int
    name: str
    width: int
    height: int


def _camera_backend() -> int:
    import cv2

    return cv2.CAP_V4L2 if sys.platform.startswith("linux") else cv2.CAP_ANY


def _camera_name(index: int) -> str:
    sysfs = Path(f"/sys/class/video4linux/video{index}/name")
    try:
        name = sysfs.read_text().strip()
        if name:
            return name
    except OSError:
        pass
    return f"Câmera {index}"


def list_cameras(max_index: int = 8) -> list[CameraInfo]:
    """Câmeras que abrem e entregam um quadro, testando os índices 0..max_index-1."""
    import cv2

    found: list[CameraInfo] = []
    for i in range(max_index):
        cap = cv2.VideoCapture(i, _camera_backend())
        try:
            if not cap.isOpened():
                continue
            ok, frame = cap.read()
            if not ok or frame is None:
                continue
            found.append(CameraInfo(i, _camera_name(i), frame.shape[1], frame.shape[0]))
        finally:
            cap.release()
    return found


class CameraSource:
    """Webcam via OpenCV. Tempo dos quadros = relógio desde a abertura."""

    duration = None
    has_audio = False
    live = True

    def __init__(self, index: int, mirror: bool = True):
        import cv2

        self.index, self.mirror = index, mirror
        self._cap = cv2.VideoCapture(index, _camera_backend())
        ok = self._cap.isOpened()
        if ok:
            # MJPG costuma liberar 30 fps em webcams USB (YUYV fica limitado pela banda)
            self._cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
            self._cap.set(cv2.CAP_PROP_FPS, 30)
        frame = self._cap.read()[1] if ok else None
        if not ok or frame is None:
            self._cap.release()
            raise CalabError(f"Não consegui abrir a câmera {index} (ela existe? está em uso?)")
        self.height, self.width = frame.shape[:2]
        fps = self._cap.get(cv2.CAP_PROP_FPS)
        self.fps = float(fps) if fps and 1 <= fps <= 240 else 30.0
        self._t0 = time.monotonic()

    def seek(self, t: float) -> None:
        pass

    def frames(self, width: int, height: int) -> Iterator[tuple[float, np.ndarray]]:
        import cv2

        while True:
            ok, frame = self._cap.read()
            if not ok or frame is None:
                return
            frame = cv2.resize(frame, (width, height), interpolation=cv2.INTER_AREA)
            if self.mirror:
                frame = frame[:, ::-1]
            yield time.monotonic() - self._t0, np.ascontiguousarray(frame[:, :, ::-1])

    def close(self) -> None:
        self._cap.release()
