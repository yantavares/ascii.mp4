import numpy as np
import pytest

from calab import assets_path
from calab.cache import CachedSource, cache_dir, cache_key, measure_fps, prerender
from calab.renderers import get_renderer
from calab.sources import FileSource

SAMPLE = assets_path("SampleVideo.mp4")


def test_cache_dir_respects_xdg(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    assert cache_dir() == tmp_path / "calab"


def test_cache_key_changes_with_size(tmp_path):
    p = tmp_path / "a.mp4"
    p.write_bytes(b"x")
    assert cache_key(p, "hq", True, 80, 24) != cache_key(p, "hq", True, 100, 24)
    assert cache_key(p, "hq", True, 80, 24) == cache_key(p, "hq", True, 80, 24)


def test_prerender_roundtrip(tmp_path):
    src = FileSource(SAMPLE)
    cached = prerender(src, get_renderer("hq"), 40, 12, tmp_path / "c.npz", lambda i, n: None)
    assert isinstance(cached, CachedSource) and cached.prerendered
    assert cached.duration == pytest.approx(src.duration) and cached.has_audio
    frames = list(cached.frames(40, 12))
    assert len(frames) == pytest.approx(133, abs=3)
    t, cf = frames[10]
    assert cf.chars.shape == (12, 40) and cf.fg.shape == (12, 40, 3)
    assert t == pytest.approx(0.4, abs=0.05)


def test_cached_source_seek(tmp_path):
    cached = prerender(FileSource(SAMPLE), get_renderer("hq"), 20, 6, tmp_path / "c.npz", lambda i, n: None)
    cached.seek(3.0)
    t, _ = next(cached.frames(20, 6))
    assert 2.95 <= t <= 3.1


def test_prerender_reuses_cache(tmp_path):
    r = get_renderer("hq")
    calls = []
    orig = r.render
    r.render = lambda rgb: (calls.append(1), orig(rgb))[1]
    p = tmp_path / "c.npz"
    prerender(FileSource(SAMPLE), r, 20, 6, p, lambda i, n: None)
    n = len(calls)
    prerender(FileSource(SAMPLE), r, 20, 6, p, lambda i, n: None)
    assert n > 0 and len(calls) == n


def test_prerender_reports_progress(tmp_path):
    seen = []
    prerender(FileSource(SAMPLE), get_renderer("ascii"), 20, 6, tmp_path / "c.npz", lambda i, n: seen.append((i, n)))
    assert seen and seen[-1][0] == seen[-1][1]


def test_measure_fps_positive_and_rewinds():
    src = FileSource(SAMPLE)
    assert measure_fps(src, get_renderer("blocks"), 40, 12, n=5) > 0
    t, _ = next(src.frames(16, 9))
    assert t == pytest.approx(0, abs=0.05)


def test_prepare_source_forced_prerender(monkeypatch, tmp_path):
    from calab import player as player_mod

    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    monkeypatch.setattr(player_mod, "terminal_size", lambda: (60, 20))
    src = player_mod.prepare_source(FileSource(SAMPLE), "hq", True, force=True, show_progress=False)
    assert isinstance(src, CachedSource)
    assert list((tmp_path / "calab").glob("*.npz"))


def test_prepare_source_skips_when_fast_enough(monkeypatch):
    from calab import player as player_mod

    monkeypatch.setattr(player_mod, "terminal_size", lambda: (60, 20))
    monkeypatch.setattr(player_mod, "measure_fps", lambda *a, **k: 1000.0)
    src = FileSource(SAMPLE)
    assert player_mod.prepare_source(src, "hq", True, show_progress=False) is src


def test_prepare_source_prerenders_when_slow(monkeypatch, tmp_path):
    from calab import player as player_mod

    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    monkeypatch.setattr(player_mod, "terminal_size", lambda: (60, 20))
    monkeypatch.setattr(player_mod, "measure_fps", lambda *a, **k: 5.0)
    assert isinstance(player_mod.prepare_source(FileSource(SAMPLE), "hq", True, show_progress=False), CachedSource)


def test_prepare_source_ignores_realtime_modes():
    from calab import player as player_mod

    src = FileSource(SAMPLE)
    assert player_mod.prepare_source(src, "blocks", True, force=True, show_progress=False) is src


def test_corrupt_cache_is_rebuilt(tmp_path):
    p = tmp_path / "c.npz"
    np.savez_compressed(p, times=np.zeros(500), idx=np.zeros((500, 4, 10), np.uint16))
    p.write_bytes(p.read_bytes()[: p.stat().st_size // 2])  # gravação interrompida
    cached = prerender(FileSource(SAMPLE), get_renderer("ascii"), 10, 4, p, lambda i, n: None)
    assert len(list(cached.frames())) > 100


def test_cache_key_includes_font(tmp_path):
    p = tmp_path / "a.mp4"
    p.write_bytes(b"x")
    a = cache_key(p, "hq", True, 80, 24)
    b = cache_key(p, "hq", True, 80, 24, font=tmp_path / "outra.ttf")
    assert a != b
