import av
import numpy as np
import pytest

from calab import assets_path
from calab.cells import CellFrame
from calab.errors import CalabError
from calab.export import export, rasterize
from calab.renderers.glyph import GlyphAtlas


def _atlas():
    return GlyphAtlas(assets_path("ComicMono.ttf"), 8, 16)


def test_rasterize_size_and_colors():
    cf = CellFrame(
        np.array([["▀", "@"]]),
        np.array([[[255, 0, 0], [0, 255, 0]]], np.uint8),
        np.array([[[0, 0, 255], [0, 0, 0]]], np.uint8),
    )
    img = rasterize(cf, _atlas())
    assert img.shape == (16, 16, 3)
    assert tuple(img[2, 2]) == (255, 0, 0) and tuple(img[14, 2]) == (0, 0, 255)
    assert img[:, 8:, 1].max() > 200  # '@' desenhado em verde


def test_rasterize_braille_and_mono():
    cf = CellFrame(np.array([[chr(0x2800 + 1), " "]]), None, None)
    img = rasterize(cf, _atlas(), background=(0, 0, 0))
    assert img[:8, :4].max() > 0  # ponto (0,0) aceso no quarto superior esquerdo
    assert img[:, 8:].max() == 0  # espaço vazio


def test_export_has_video_and_audio(tmp_path):
    out = export(assets_path("SampleVideo.mp4"), tmp_path / "o.mp4", "hq", True, False, cols=60)
    with av.open(str(out)) as c:
        assert sorted(s.type for s in c.streams) == ["audio", "video"]
        assert 5.0 < float(c.duration / av.time_base) < 5.6
        v = c.streams.video[0]
        assert v.codec_context.width == 480 and v.codec_context.width % 2 == 0


def test_export_without_audio(tmp_path, silent_video):
    out = export(silent_video, tmp_path / "o.mp4", "blocks", True, False, cols=20)
    with av.open(str(out)) as c:
        assert [s.type for s in c.streams] == ["video"]


def test_export_reports_progress(tmp_path, silent_video):
    seen = []
    export(silent_video, tmp_path / "o.mp4", "ascii", False, True, cols=20, progress=lambda i, n: seen.append((i, n)))
    assert seen and seen[-1][0] == seen[-1][1] == 10


def test_export_keeps_variable_frame_timing(tmp_path):
    from conftest import make_vfr_video

    src, times = make_vfr_video(tmp_path)
    out = export(src, tmp_path / "o.mp4", "blocks", True, False, cols=20)
    with av.open(str(out)) as c:
        got = [f.time for f in c.decode(video=0)]
    assert len(got) == len(times)
    assert got[-1] == pytest.approx(times[-1], abs=0.15)  # 4,0 s, não 2,4 s


def test_export_refuses_to_overwrite_input(tmp_path):
    import shutil

    src = tmp_path / "v.mp4"
    shutil.copy(assets_path("SampleVideo.mp4"), src)
    size = src.stat().st_size
    with pytest.raises(CalabError, match="mesmo arquivo"):
        export(src, src, "ascii", False, False, cols=20)
    assert src.stat().st_size == size


def test_export_bad_output_is_friendly(tmp_path, silent_video):
    with pytest.raises(CalabError, match="Pasta de saída não existe"):
        export(silent_video, tmp_path / "nao" / "o.mp4", "ascii", False, False, cols=20)
    with pytest.raises(CalabError, match="extensão"):
        export(silent_video, tmp_path / "o.xyz", "ascii", False, False, cols=20)


def test_failed_export_leaves_no_partial_file(tmp_path, silent_video, monkeypatch):
    import calab.export as ex

    def boom(*a, **k):
        raise RuntimeError("falhou")

    monkeypatch.setattr(ex, "rasterize", boom)
    with pytest.raises(RuntimeError):
        export(silent_video, tmp_path / "o.mp4", "ascii", False, False, cols=20)
    assert not list(tmp_path.glob("o*.mp4"))
