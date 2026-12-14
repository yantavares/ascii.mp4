"""Relógios de reprodução: de parede (sem áudio) ou guiado pela posição do áudio."""

from __future__ import annotations

import time

from calab.audio import PcmStream


class WallClock:
    def __init__(self) -> None:
        self._origin = time.monotonic()
        self._paused_at: float | None = None

    def time(self) -> float:
        now = self._paused_at if self._paused_at is not None else time.monotonic()
        return now - self._origin

    @property
    def paused(self) -> bool:
        return self._paused_at is not None

    @paused.setter
    def paused(self, value: bool) -> None:
        if value and self._paused_at is None:
            self._paused_at = time.monotonic()
        elif not value and self._paused_at is not None:
            self._origin += time.monotonic() - self._paused_at
            self._paused_at = None

    def seek(self, t: float) -> None:
        now = self._paused_at if self._paused_at is not None else time.monotonic()
        self._origin = now - t


class AudioClock:
    """O tempo é o que o dispositivo de áudio já tocou; após o fim do áudio, segue o relógio de parede."""

    def __init__(self, stream: PcmStream, latency: float = 0.0):
        self.stream, self.latency = stream, latency
        self._tail = WallClock()
        self._tail_started = False

    def time(self) -> float:
        if self.stream.finished:
            if not self._tail_started:
                self._tail.seek(self.stream.duration)
                self._tail.paused = self.stream.paused
                self._tail_started = True
            return self._tail.time()
        return max(0.0, self.stream.position - self.latency)

    @property
    def paused(self) -> bool:
        return self.stream.paused

    @paused.setter
    def paused(self, value: bool) -> None:
        self.stream.paused = value
        self._tail.paused = value

    def seek(self, t: float) -> None:
        self._tail_started = False
        self.stream.seek(t)
        if t >= self.stream.duration:
            self._tail.seek(t)
            self._tail_started = True
