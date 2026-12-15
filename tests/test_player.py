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


def test_should_prerender():
    from calab.player import should_prerender

    # a medição não inclui escrever no terminal: exige folga de 30% sobre o FPS do vídeo
    assert should_prerender(18.0, 25.0)
    assert should_prerender(30.0, 25.0)
    assert not should_prerender(33.0, 25.0)


def test_adapt_cols_for_slow_live_render():
    from calab.player import adapt_cols

    assert adapt_cols(100, 0.10) == 90  # 10 fps < 15 → reduz 10%
    assert adapt_cols(100, 0.03) == 100
    assert adapt_cols(42, 0.20) == 40  # nunca abaixo de 40
    assert adapt_cols(40, 0.20) == 40


class FakeCached:
    prerendered = True
    width, height, fps, duration, has_audio = 64, 36, 25.0, 1.0, False
    rows, cols = 5, 10

    def __init__(self, origin):
        self.origin = origin

    def seek(self, t):
        pass

    def frames(self, w=0, h=0):
        from calab.cells import CellFrame

        for i in range(3):
            yield i * 0.0, CellFrame(np.full((5, 10), "#"), None, None)

    def close(self):
        pass


def test_prerendered_source_draws_without_renderer(monkeypatch):
    from calab import player as player_mod

    monkeypatch.setattr(player_mod, "terminal_size", lambda: (80, 24))
    p = player_mod.Player(FakeCached(LateSource(WallClock())), _state(mode="hq"), "x")
    p.clock = WallClock()
    p.renderer = lambda: (_ for _ in ()).throw(AssertionError("renderer usado"))
    screen = FakeScreen([])
    p._loop(screen)
    assert screen.writes == 3


def test_mode_change_leaves_cache_for_original_source(monkeypatch):
    from calab import player as player_mod

    monkeypatch.setattr(player_mod, "terminal_size", lambda: (80, 24))
    clock = WallClock()
    origin = LateSource(clock)
    p = player_mod.Player(FakeCached(origin), _state(mode="hq"), "x")
    p.clock = clock
    p._loop(FakeScreen(["m", None, "q"]))
    assert p.source is origin and p.state.mode == "ascii"


class EndingSource:
    """Fonte sem duração conhecida (ex.: WebM gravado como stream) com quadros a 25 fps."""

    width, height, fps, has_audio = 64, 36, 25.0, False
    duration = None
    live = False

    def seek(self, t):
        pass

    def frames(self, w, h):
        for i in range(10):
            yield i * 0.04, np.zeros((h, w, 3), np.uint8)

    def close(self):
        pass


def test_file_without_duration_respects_timing_and_ends_cleanly(monkeypatch):
    import time as _t

    from calab import player as player_mod

    class SleepyScreen(FakeScreen):
        def read_key(self, timeout):
            _t.sleep(timeout)
            return None

    monkeypatch.setattr(player_mod, "terminal_size", lambda: (80, 24))
    p = player_mod.Player(EndingSource(), _state(), "x")
    p.clock = WallClock()
    start = _t.monotonic()
    p._loop(SleepyScreen([]))  # não pode levantar StopIteration
    assert _t.monotonic() - start >= 0.3  # 10 quadros a 25 fps ≈ 0,36 s, não instantâneo


def test_live_source_that_stops_gives_friendly_error(monkeypatch):
    from calab import player as player_mod
    from calab.errors import CalabError

    class DeadCamera(EndingSource):
        live = True

    monkeypatch.setattr(player_mod, "terminal_size", lambda: (80, 24))
    p = player_mod.Player(DeadCamera(), _state(), "x")
    p.clock = WallClock()
    with pytest.raises(CalabError, match="câmera parou"):
        p._loop(FakeScreen([]))


def test_status_line_file_without_duration_shows_elapsed():
    line = status_line("pipe.webm", "blocks", 25, 3.2, None, False, 200, live=False)
    assert "ao vivo" not in line and "00:03" in line and "←/→" not in line


def test_status_line_live_flag():
    assert "ao vivo" in status_line("Câmera 0", "blocks", 30, 1.0, None, False, 200, live=True)
