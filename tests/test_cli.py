from calab import assets_path
from calab.cli import main


def test_version(capsys):
    assert main(["--version"]) == 0
    assert "calab 0.1.0" in capsys.readouterr().out


def test_assets_exist():
    assert assets_path("ComicMono.ttf").is_file()
    assert assets_path("SampleVideo.mp4").is_file()


import shutil

import pytest


def test_play_missing_file_is_friendly(capsys):
    assert main(["play", "/nao/existe.mp4"]) == 1
    err = capsys.readouterr().err
    assert "Arquivo não encontrado" in err and "Traceback" not in err


def test_unknown_mode_rejected():
    with pytest.raises(SystemExit):
        main(["play", "x.mp4", "--mode", "nope"])


def test_cams_without_cameras(monkeypatch, capsys):
    monkeypatch.setattr("calab.cli.list_cameras", lambda *a, **k: [])
    assert main(["cams"]) == 1
    assert "Nenhuma câmera encontrada" in capsys.readouterr().err


def test_export_cli_default_name(tmp_path):
    src = tmp_path / "v.mp4"
    shutil.copy(assets_path("SampleVideo.mp4"), src)
    assert main(["export", str(src), "--width", "40"]) == 0
    assert (tmp_path / "v_calab.mp4").is_file()


def test_play_passes_options(monkeypatch):
    calls = {}
    monkeypatch.setattr("calab.cli.play", lambda source, mode, color, motion, title, **kw: calls.update(
        mode=mode, color=color, motion=motion, title=title, **kw))
    assert main(["play", str(assets_path("SampleVideo.mp4")), "--mode", "braille", "--mono", "--motion",
                 "--no-audio", "--width", "90"]) == 0
    assert calls["mode"] == "braille" and calls["color"] is False and calls["motion"] is True
    assert calls["audio"] is False and calls["max_cols"] == 90 and calls["title"] == "SampleVideo.mp4"


def test_demo_loops_sample(monkeypatch):
    calls = {}
    monkeypatch.setattr("calab.cli.play", lambda source, mode, color, motion, title, **kw: calls.update(
        mode=mode, path=source.path, **kw))
    assert main(["demo"]) == 0
    assert calls["mode"] == "ascii" and calls["loop"] is True and calls["path"].name == "SampleVideo.mp4"


def test_render_forces_prerender(monkeypatch):
    calls = {}
    monkeypatch.setattr("calab.cli.play", lambda source, mode, color, motion, title, **kw: calls.update(mode=mode, **kw))
    assert main(["render", str(assets_path("SampleVideo.mp4"))]) == 0
    assert calls["mode"] == "hq" and calls["force_prerender"] is True


def test_export_of_bundled_sample_goes_to_current_dir(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert main(["export", str(assets_path("SampleVideo.mp4")), "--width", "20", "--mode", "ascii"]) == 0
    assert (tmp_path / "SampleVideo_calab.mp4").is_file()
    assert not assets_path("SampleVideo_calab.mp4").exists()


def test_export_cli_bad_output_is_friendly(tmp_path, capsys):
    assert main(["export", str(assets_path("SampleVideo.mp4")), "-o", str(tmp_path / "x.xyz")]) == 1
    assert "Traceback" not in capsys.readouterr().err


def test_default_mode_is_ascii_everywhere(monkeypatch):
    from calab import menu
    from calab.cli import build_parser

    parser = build_parser()
    for argv in (["play", "x.mp4"], ["cam"], ["cams"], ["export", "x.mp4"], ["demo"], ["render", "x.mp4"]):
        assert parser.parse_args(argv).mode == "ascii", argv
    assert menu.Choice("play").mode == "ascii"
    assert menu.DEFAULT_MODE == "ascii"
