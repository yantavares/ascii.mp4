import numpy as np
import pytest

from calab import assets_path
from calab.audio import PcmStream, load_audio


def test_load_audio_stereo_48k():
    pcm = load_audio(assets_path("SampleVideo.mp4"))
    assert pcm.dtype == np.int16 and pcm.shape[1] == 2
    assert abs(len(pcm) / 48000 - 5.3) < 0.2
    assert np.abs(pcm).max() > 1000  # não é silêncio


def test_no_audio_track(silent_video):
    assert load_audio(silent_video) is None


def test_pcm_stream_pause_and_seek():
    s = PcmStream(np.ones((48000, 2), np.int16))
    s.read(4800)
    assert s.position == pytest.approx(0.1)
    s.paused = True
    assert not s.read(100).any()
    assert s.position == pytest.approx(0.1)
    s.paused = False
    s.seek(0.5)
    assert s.position == pytest.approx(0.5)
    s.seek(2.0)
    assert s.finished and not s.read(10).any()


def test_pcm_stream_read_shape_at_end():
    s = PcmStream(np.ones((100, 2), np.int16))
    chunk = s.read(150)
    assert chunk.shape == (150, 2) and chunk[:100].all() and not chunk[100:].any()
    assert s.finished


def test_audio_aligned_to_video_start():
    from pathlib import Path

    pcm = load_audio(Path(__file__).parent / "data" / "offset.ts")
    # áudio começa ~23 ms antes do vídeo: esse trecho é descartado, não vira atraso
    assert abs(len(pcm) / 48000 - 4.0) < 0.06


def test_late_audio_is_padded_to_video_start():
    from pathlib import Path

    pcm = load_audio(Path(__file__).parent / "data" / "late_audio.ts")  # áudio começa ~0,98 s depois do vídeo
    first_sound = int(np.argmax(np.abs(pcm[:, 0]) > 500)) / 48000
    assert 0.9 < first_sound < 1.1
