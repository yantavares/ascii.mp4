"""Laço de reprodução: escolhe o quadro pelo relógio, renderiza, desenha e trata as teclas."""

from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass, replace
from pathlib import Path

from calab.audio import AudioPlayer, PcmStream, load_audio
from calab.cells import encode
from calab.clock import AudioClock, WallClock
from calab.geometry import MIN_COLS, MIN_ROWS, cell_aspect, fit, terminal_size
from calab.motion import MotionEffect
from calab.renderers import REALTIME_MODES, get_renderer
from calab.sources import Source
from calab.terminal import Screen

SEEK_STEP = 5.0
AUDIO_LATENCY = 0.05
HELP = "[espaço] pausa  [←/→] ±5s  [m] modo  [c] cor  [d] movimento  [h] oculta  [q] sai"
HELP_LIVE = "[espaço] pausa  [m] modo  [c] cor  [d] movimento  [h] oculta  [q] sai"


@dataclass
class PlayerState:
    mode: str
    color: bool
    motion: bool
    paused: bool = False
    show_status: bool = True
    quit: bool = False
    seek_by: float = 0.0


def handle_key(state: PlayerState, key: str, seekable: bool) -> PlayerState:
    if key in ("q", "Q", "esc"):
        return replace(state, quit=True)
    if key == "space":
        return replace(state, paused=not state.paused)
    if key in ("left", "right") and seekable:
        return replace(state, seek_by=SEEK_STEP if key == "right" else -SEEK_STEP)
    if key in ("m", "M"):
        if state.mode in REALTIME_MODES:
            nxt = REALTIME_MODES[(REALTIME_MODES.index(state.mode) + 1) % len(REALTIME_MODES)]
        else:
            nxt = REALTIME_MODES[0]
        return replace(state, mode=nxt)
    if key in ("c", "C"):
        return replace(state, color=not state.color)
    if key in ("d", "D"):
        return replace(state, motion=not state.motion)
    if key in ("h", "H"):
        return replace(state, show_status=not state.show_status)
    return state


def _mmss(t: float) -> str:
    t = max(0, int(t))
    return f"{t // 60:02d}:{t % 60:02d}"


def status_line(title: str, mode: str, fps: float, t: float, duration: float | None, paused: bool, cols: int) -> str:
    icon = "⏸" if paused else "▶"
    when = f"{_mmss(t)} / {_mmss(duration)}" if duration else "● ao vivo"
    help_text = HELP if duration else HELP_LIVE
    line = f"{icon} {title} · {mode} · {fps:.1f} fps · {when} · {help_text}"
    return line[: max(0, cols)]


def layout(
    term_cols: int,
    term_rows: int,
    src_w: int,
    src_h: int,
    show_status: bool,
    aspect: float,
    max_cols: int | None = None,
) -> tuple[int, int, int, int] | None:
    if term_cols < MIN_COLS or term_rows < MIN_ROWS:
        return None
    avail_rows = term_rows - 1 if show_status else term_rows
    avail_cols = min(term_cols, max_cols) if max_cols else term_cols
    cols, rows = fit(src_w, src_h, avail_cols, avail_rows, aspect)
    return cols, rows, (term_cols - cols) // 2, (avail_rows - rows) // 2


class _FpsMeter:
    def __init__(self) -> None:
        self._ticks: deque[float] = deque(maxlen=60)

    def tick(self) -> None:
        self._ticks.append(time.monotonic())

    def reset(self) -> None:
        self._ticks.clear()

    @property
    def fps(self) -> float:
        if len(self._ticks) < 2:
            return 0.0
        span = self._ticks[-1] - self._ticks[0]
        return (len(self._ticks) - 1) / span if span > 0 else 0.0


def _start_audio(source: Source, audio: bool) -> tuple[AudioClock | WallClock, AudioPlayer | None, str]:
    path = getattr(source, "path", None)
    if not audio or not source.has_audio or path is None:
        return WallClock(), None, ""
    pcm = load_audio(path)
    if pcm is None:
        return WallClock(), None, ""
    stream = PcmStream(pcm)
    player = AudioPlayer(stream)
    try:
        player.start()
    except Exception:
        return WallClock(), None, " · sem saída de áudio"
    return AudioClock(stream, latency=AUDIO_LATENCY), player, ""


class Player:
    def __init__(
        self,
        source: Source,
        state: PlayerState,
        title: str,
        loop: bool = False,
        audio: bool = True,
        max_cols: int | None = None,
        font: Path | None = None,
    ):
        self.source, self.state, self.title = source, state, title
        self.loop, self.audio, self.max_cols, self.font = loop, audio, max_cols, font
        self.seekable = source.duration is not None
        self.motion = MotionEffect()
        self.fps = _FpsMeter()
        self.aspect = cell_aspect()
        self._renderers: dict[tuple[str, bool], object] = {}
        self.note = ""

    # -- auxiliares -------------------------------------------------------
    def renderer(self):
        key = (self.state.mode, self.state.color)
        if key not in self._renderers:
            self._renderers[key] = get_renderer(self.state.mode, self.state.color, self.font)
        return self._renderers[key]

    def _status(self, screen: Screen, term_cols: int, term_rows: int) -> str:
        if not self.state.show_status:
            return ""
        line = status_line(
            self.title + self.note,
            self.state.mode,
            self.fps.fps,
            self.clock.time(),
            self.source.duration,
            self.state.paused,
            term_cols,
        )
        return f"\x1b[{term_rows};1H\x1b[0m\x1b[2K\x1b[38;2;150;160;175m{line}\x1b[0m"

    def _apply(self, old: PlayerState) -> bool:
        """Aplica efeitos colaterais de uma mudança de estado; True se o fluxo de quadros deve reiniciar."""
        restart = False
        st = self.state
        if st.paused != old.paused:
            self.clock.paused = st.paused
            self.fps.reset()
        if st.seek_by:
            target = self.clock.time() + st.seek_by
            if self.source.duration:
                target = min(max(0.0, target), max(0.0, self.source.duration - 0.2))
            self.clock.seek(target)
            self.state = replace(st, seek_by=0.0)
            restart = True
        if (st.mode, st.color) != (old.mode, old.color) or st.show_status != old.show_status:
            restart = True
        if st.motion != old.motion:
            self.motion.reset()
        return restart

    def _handle(self, key: str) -> bool:
        old = self.state
        self.state = handle_key(old, key, self.seekable)
        return self._apply(old)

    # -- laço principal ---------------------------------------------------
    def run(self) -> None:
        self.clock, audio_player, self.note = _start_audio(self.source, self.audio)
        try:
            with Screen() as screen:
                self._loop(screen)
        finally:
            if audio_player is not None:
                audio_player.close()

    def _loop(self, screen: Screen) -> None:
        frames = None
        current_layout = None
        frame_dur = 1.0 / max(1.0, self.source.fps)
        last_drawn = ""
        while not self.state.quit:
            tc, tr = terminal_size()
            lay = layout(tc, tr, self.source.width, self.source.height, self.state.show_status, self.aspect, self.max_cols)
            if lay != current_layout:
                current_layout, frames = lay, None
                screen.clear()
            if lay is None:
                msg = "Aumente o terminal"
                screen.write(f"\x1b[2J\x1b[{max(1, tr // 2)};{max(1, (tc - len(msg)) // 2 + 1)}H{msg}")
                key = screen.read_key(0.2)
                if key:
                    self._handle(key)
                continue
            cols, rows, left, top = lay

            if self.state.paused:
                if last_drawn:
                    screen.write(last_drawn + self._status(screen, tc, tr))
                key = screen.read_key(0.25)
                if key and self._handle(key):
                    frames = None
                    screen.clear()
                continue

            renderer = self.renderer()
            if frames is None:
                pw, ph = renderer.pixel_size(cols, rows)
                self.source.seek(self.clock.time())
                frames = self.source.frames(pw, ph)
                self.motion.reset()
                self.fps.reset()

            # próximo quadro que ainda não está atrasado
            try:
                t, rgb = next(frames)
                if self.seekable:
                    now = self.clock.time()
                    while t < now - frame_dur:
                        t, rgb = next(frames)
            except StopIteration:
                if self.loop and self.seekable:
                    self.clock.seek(0.0)
                    frames = None
                    continue
                if self.seekable:
                    return
                raise
            # espera a hora do quadro atendendo teclas
            # (sempre consulta o teclado ao menos uma vez, mesmo atrasado)
            restart = False
            while True:
                wait = t - self.clock.time() if self.seekable else 0.0
                key = screen.read_key(max(0.0, wait))
                if key:
                    restart = self._handle(key)
                if restart or self.state.quit or self.state.paused:
                    break
                if not key and wait <= 0:
                    break
            if restart:
                frames = None
                screen.clear()
                continue
            if self.state.quit:
                break
            if self.state.paused:
                continue

            cells = renderer.render(rgb)
            if self.state.motion:
                cells = self.motion.apply(rgb, cells)
            last_drawn = encode(cells, left=left, top=top)
            self.fps.tick()
            screen.write(last_drawn + self._status(screen, tc, tr))


def play(
    source: Source,
    mode: str,
    color: bool,
    motion: bool,
    title: str,
    loop: bool = False,
    audio: bool = True,
    max_cols: int | None = None,
    font: Path | None = None,
) -> None:
    state = PlayerState(mode=mode, color=color, motion=motion)
    Player(source, state, title, loop=loop, audio=audio, max_cols=max_cols, font=font).run()
