from pathlib import Path

import numpy as np
import pytest

from calab import assets_path
from calab.errors import CalabError
from calab.sources import FileSource

SAMPLE = assets_path("SampleVideo.mp4")


def test_file_source_metadata():
    s = FileSource(SAMPLE)
    assert (s.width, s.height) == (1280, 720) and round(s.fps) == 25
    assert 5.0 < s.duration < 5.5 and s.has_audio


def test_frames_are_resized_rgb():
    t, rgb = next(FileSource(SAMPLE).frames(64, 36))
    assert rgb.shape == (36, 64, 3) and rgb.dtype == np.uint8
    assert t == pytest.approx(0, abs=0.05)


def test_seek():
    s = FileSource(SAMPLE)
    s.seek(3.0)
    t, _ = next(s.frames(16, 9))
    assert 2.95 <= t <= 3.2


def test_frames_restart_from_beginning():
    s = FileSource(SAMPLE)
    n = sum(1 for _ in s.frames(16, 9))
    assert abs(n - 133) <= 3
    t, _ = next(s.frames(16, 9))
    assert t == pytest.approx(0, abs=0.05)


def test_missing_file():
    with pytest.raises(CalabError, match="Arquivo não encontrado"):
        FileSource(Path("/nao/existe.mp4"))


def test_not_a_video(tmp_path):
    p = tmp_path / "x.mp4"
    p.write_text("oi")
    with pytest.raises(CalabError, match="como vídeo"):
        FileSource(p)


def test_silent_video_has_no_audio(silent_video):
    assert not FileSource(silent_video).has_audio


ROTATED = Path(__file__).parent / "data" / "rotated90.mp4"  # 64×36 armazenado, vermelho à esquerda, rotação 90°


def test_rotated_video_is_displayed_upright():
    s = FileSource(ROTATED)
    assert (s.width, s.height) == (36, 64)
    _, rgb = next(s.frames(18, 32))
    assert rgb.shape == (32, 18, 3)
    # como o ffmpeg mostra: a metade vermelha (esquerda no arquivo) vai para baixo
    assert rgb[-2, 9, 0] > 150 and rgb[1, 9, 0] < 100


OFFSET_TS = Path(__file__).parent / "data" / "offset.ts"  # vídeo começa em 1,6 s, áudio em ~1,58 s


def test_stream_start_offset_is_removed():
    s = FileSource(OFFSET_TS)
    t, _ = next(s.frames(16, 9))
    assert t == pytest.approx(0, abs=0.05)
    assert 3.9 <= s.duration <= 4.1


def test_seek_in_transport_stream_returns_frames():
    s = FileSource(OFFSET_TS)
    for target in (1.0, 2.0, 3.0):
        s.seek(target)
        t, _ = next(s.frames(16, 9))
        assert target - 0.05 <= t <= target + 0.3
