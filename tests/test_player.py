import numpy as np
import pytest

from calab.audio import PcmStream
from calab.clock import AudioClock, WallClock
from calab.player import PlayerState, handle_key, layout, status_line


def _state(**kw):
    base = dict(mode="blocks", color=True, motion=False)
    base.update(kw)
    return PlayerState(**base)


def test_handle_key_cycle_modes():
    assert handle_key(_state(), "m", True).mode == "braille"
    assert handle_key(_state(mode="braille"), "m", True).mode == "ascii"
    assert handle_key(_state(mode="hq"), "m", True).mode == "ascii"


def test_handle_key_toggles():
    s = _state()
    assert handle_key(s, "space", True).paused
    assert handle_key(s, "c", True).color is False
    assert handle_key(s, "d", True).motion is True
    assert handle_key(s, "h", True).show_status is False
    assert handle_key(s, "q", True).quit and handle_key(s, "esc", True).quit


def test_seek_only_when_seekable():
    s = _state()
    assert handle_key(s, "right", True).seek_by == 5
    assert handle_key(s, "left", True).seek_by == -5
    assert handle_key(s, "right", False).seek_by == 0


def test_status_line_truncates():
    line = status_line("SampleVideo.mp4", "blocks", 24.8, 3.2, 5.3, False, 30)
    assert len(line) <= 30 and line.startswith("▶")


def test_status_line_content():
    line = status_line("SampleVideo.mp4", "blocks", 24.8, 3.2, 5.3, True, 200)
    assert line.startswith("⏸") and "00:03 / 00:05" in line and "24.8 fps" in line


def test_status_line_live_source():
    assert "ao vivo" in status_line("Câmera 0", "blocks", 30, 12.0, None, False, 200)


def test_layout_too_small_and_centered():
    assert layout(15, 5, 1280, 720, True, 0.5) is None
    cols, rows, left, top = layout(200, 41, 1280, 720, True, 0.5)
    assert (cols, rows) == (142, 40) and left == 29 and top == 0


def test_layout_respects_max_cols():
    assert layout(200, 60, 1280, 720, True, 0.5, max_cols=80)[:2] == (80, 22)


def test_audio_clock_follows_stream():
    st = PcmStream(np.zeros((48000, 2), np.int16))
    c = AudioClock(st)
    st.read(24000)
    assert c.time() == pytest.approx(0.5)
    c.paused = True
    assert st.paused


def test_wall_clock_pause_and_seek():
    c = WallClock()
    c.seek(10.0)
    assert c.time() == pytest.approx(10.0, abs=0.05)
    c.paused = True
    t = c.time()
    assert c.time() == t


class FakeScreen:
    def __init__(self, keys):
        self.keys = list(keys)
        self.writes = 0

    def write(self, s):
        self.writes += 1

    def clear(self):
        pass

    def read_key(self, timeout):
        return self.keys.pop(0) if self.keys else None


class LateSource:
    """Cada quadro chega levemente atrasado (como quando renderizar é mais lento que o vídeo)."""

    width, height, fps, duration, has_audio = 64, 36, 25.0, 1000.0, False

    def __init__(self, clock):
        self.clock = clock

    def seek(self, t):
        pass

    def frames(self, w, h):
        for _ in range(50):
            yield self.clock.time() - 0.01, np.zeros((h, w, 3), np.uint8)

    def close(self):
        pass


def test_keys_handled_even_when_playback_is_late(monkeypatch):
    from calab import player as player_mod

    monkeypatch.setattr(player_mod, "terminal_size", lambda: (80, 24))
    clock = WallClock()
    p = player_mod.Player(LateSource(clock), _state(), "x")
    p.clock = clock
    screen = FakeScreen(["q"])
    p._loop(screen)
    assert p.state.quit and screen.writes <= 3
