"""Áudio: extração do vídeo (PyAV) e reprodução (miniaudio), com posição para sincronia."""

from __future__ import annotations

import threading
from pathlib import Path

import av
import numpy as np

from calab.sources import video_start

SAMPLE_RATE = 48000
CHANNELS = 2


def load_audio(path: Path) -> np.ndarray | None:
    """Faixa de áudio inteira como int16 (n×2, 48 kHz), ou None se o arquivo não tiver áudio."""
    try:
        container = av.open(str(path))
    except (av.error.FFmpegError, OSError):
        return None
    with container:
        if not container.streams.audio:
            return None
        stream = container.streams.audio[0]
        resampler = av.AudioResampler(format="s16", layout="stereo", rate=SAMPLE_RATE)
        chunks: list[np.ndarray] = []
        first_time: float | None = None
        try:
            for frame in container.decode(stream):
                if first_time is None and frame.time is not None:
                    first_time = frame.time
                for out in resampler.resample(frame):
                    chunks.append(out.to_ndarray().reshape(-1, CHANNELS))
        except av.error.FFmpegError:
            pass
        for out in resampler.resample(None):
            chunks.append(out.to_ndarray().reshape(-1, CHANNELS))
        video0 = video_start(container.streams.video[0]) if container.streams.video else 0.0
    if not chunks:
        return None
    pcm = np.concatenate(chunks)
    # alinha ao 1º quadro de vídeo: o tempo 0 do player é o início do vídeo
    shift = int(round(((first_time if first_time is not None else video0) - video0) * SAMPLE_RATE))
    if shift > 0:
        pcm = np.concatenate([np.zeros((shift, CHANNELS), np.int16), pcm])
    elif shift < 0:
        pcm = pcm[-shift:]
    return np.ascontiguousarray(pcm, dtype=np.int16)


class PcmStream:
    """Cursor sobre o PCM: entrega blocos ao dispositivo e informa a posição tocada."""

    def __init__(self, pcm: np.ndarray, rate: int = SAMPLE_RATE):
        self.pcm, self.rate = pcm, rate
        self._pos = 0
        self._lock = threading.Lock()
        self.paused = False

    @property
    def position(self) -> float:
        return self._pos / self.rate

    @property
    def duration(self) -> float:
        return len(self.pcm) / self.rate

    @property
    def finished(self) -> bool:
        return self._pos >= len(self.pcm)

    def seek(self, t: float) -> None:
        with self._lock:
            self._pos = int(min(max(0.0, t), self.duration) * self.rate)

    def read(self, nframes: int) -> np.ndarray:
        out = np.zeros((nframes, CHANNELS), np.int16)
        with self._lock:
            if self.paused or self._pos >= len(self.pcm):
                return out
            chunk = self.pcm[self._pos : self._pos + nframes]
            out[: len(chunk)] = chunk
            self._pos += nframes if len(chunk) == nframes else len(chunk)
            if len(chunk) < nframes:
                self._pos = len(self.pcm)
        return out


class AudioPlayer:
    """Toca um ``PcmStream`` no dispositivo padrão. ``start`` levanta erro se não houver saída."""

    def __init__(self, stream: PcmStream):
        self.stream = stream
        self._device = None

    def _generator(self):
        nframes = yield b""
        while True:
            nframes = yield self.stream.read(nframes)

    def start(self) -> None:
        import miniaudio

        self._device = miniaudio.PlaybackDevice(
            output_format=miniaudio.SampleFormat.SIGNED16,
            nchannels=CHANNELS,
            sample_rate=self.stream.rate,
            buffersize_msec=60,
            app_name="calab",
        )
        gen = self._generator()
        next(gen)
        self._device.start(gen)

    def close(self) -> None:
        if self._device is not None:
            self._device.close()
            self._device = None
